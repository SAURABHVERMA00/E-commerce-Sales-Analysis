"""Any website: an address that returns orders as JSON or as a CSV / Excel file.

This covers custom shops, other platforms' export links and reporting APIs.
Nothing is known about the layout in advance, so the result goes through the
same column detection as an uploaded file and the user confirms the mapping.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pandas as pd

from app.services.connectors.base import ConfigField, Connector, ConnectorError, Fetcher, FetchResult, next_link, parse_json

TABLE_EXTENSIONS = {".csv", ".tsv", ".txt", ".xlsx"}
# Names shops commonly use for the list of items inside an order, best first.
ITEM_KEYS = ("line_items", "lineItems", "items", "order_items", "orderItems", "lines", "order_lines", "products", "details")
NEXT_KEYS = ("next", "next_page_url", "next_url", "nextPage")
MONEY_WORDS = ("total", "amount", "price", "subtotal", "tax", "discount", "shipping", "revenue", "sales", "paid")
ITEM_VALUE_WORDS = ("total", "amount", "price", "subtotal", "revenue")
ISO_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
MAX_ROWS = 2_000_000
SAMPLE = 200


def address(value: str) -> str:
    return value.strip() if "://" in value else "https://" + value.strip()


def credentials(config: dict) -> tuple[dict, tuple | None]:
    kind = config.get("auth") or "none"
    if kind == "bearer":
        if not config.get("token"):
            raise ConnectorError("Fill in: Token or key.")
        return {"Authorization": f"Bearer {config['token']}"}, None
    if kind == "header":
        if not config.get("token") or not config.get("header_name"):
            raise ConnectorError("Fill in: Header name and Token or key.")
        if not re.fullmatch(r"[A-Za-z0-9-]+", config["header_name"]):
            raise ConnectorError("The header name may contain only letters, digits and hyphens, for example X-API-Key.")
        return {config["header_name"]: config["token"]}, None
    if kind == "basic":
        if not config.get("username"):
            raise ConnectorError("Fill in: User name.")
        return {}, (config["username"], config.get("token") or "")
    return {}, None


def _is_records(value) -> bool:
    return isinstance(value, list) and len(value) > 0 and all(isinstance(item, dict) for item in value[:5])


def find_records(payload, path: str = "") -> list[dict]:
    """The list of orders inside a JSON answer: the answer itself, a named key, or the longest list of objects."""
    if path:
        for key in path.split("."):
            if not isinstance(payload, dict) or key not in payload:
                raise ConnectorError(f"The answer has no '{path}' entry. Leave 'Where the orders are' empty to find the list automatically.")
            payload = payload[key]
        if isinstance(payload, list):
            return [item for item in payload if isinstance(item, dict)]
        raise ConnectorError(f"'{path}' is not a list of orders.")
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        lists = [value for value in payload.values() if _is_records(value)]
        if lists:
            return max(lists, key=len)
        for value in payload.values():            # one level down, e.g. {"data": {"orders": [...]}}
            if isinstance(value, dict):
                nested = [inner for inner in value.values() if _is_records(inner)]
                if nested:
                    return max(nested, key=len)
    return []


def body_next(payload) -> str | None:
    """An address of the next page given inside the answer, as many APIs do."""
    if not isinstance(payload, dict):
        return None
    places = [payload] + [payload[key] for key in ("links", "pagination", "meta", "paging") if isinstance(payload.get(key), dict)]
    for place in places:
        for key in NEXT_KEYS:
            value = place.get(key)
            if isinstance(value, str) and (value.startswith("http") or value.startswith("/")):
                return value
    return None


def flatten(record: dict, prefix: str = "") -> dict:
    """{'customer': {'city': 'Pune'}} -> {'customer.city': 'Pune'}. Lists of objects are left out."""
    flat = {}
    for key, value in record.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(flatten(value, f"{name}."))
        elif isinstance(value, list):
            if value and all(not isinstance(item, (dict, list)) for item in value):
                flat[name] = ", ".join(str(item) for item in value)
        else:
            flat[name] = value
    return flat


def item_key(records: list[dict]) -> str | None:
    """The key holding each order's line items, if the orders are nested."""
    sample = records[:SAMPLE]
    counts: dict = {}
    for record in sample:
        for key, value in record.items():
            if _is_records(value):
                counts[key] = counts.get(key, 0) + 1
    common = [key for key, count in counts.items() if count >= len(sample) / 2]
    for preferred in ITEM_KEYS:
        if preferred in common:
            return preferred
    return max(common, key=counts.get) if len(common) == 1 else None


def to_frame(records: list[dict]) -> tuple[pd.DataFrame, str | None]:
    """One row per order line. Orders with a list of items are split into one row per item."""
    key = item_key(records)
    if key is None:
        return pd.DataFrame([flatten(record) for record in records]), None
    rows = []
    for record in records:
        parent = flatten({name: value for name, value in record.items() if name != key})
        items = [item for item in (record.get(key) or []) if isinstance(item, dict)]
        for item in items or [{}]:
            rows.append(parent | flatten(item, "item."))
    return pd.DataFrame(rows), key


def tidy_timestamps(frame: pd.DataFrame) -> pd.DataFrame:
    """'2024-03-05T14:30:00.000Z' -> '2024-03-05 14:30:00', so every date reads the same way."""
    for column in frame.columns:
        values = frame[column].dropna()
        if values.empty or not all(isinstance(value, str) for value in values.head(SAMPLE)):
            continue
        if values.head(SAMPLE).str.match(ISO_TIMESTAMP).mean() >= 0.8:
            frame[column] = frame[column].where(frame[column].isna(), frame[column].astype(str).str.slice(0, 19).str.replace("T", " "))
    return frame


def repeated_money_columns(frame: pd.DataFrame) -> list[str]:
    """Order-level totals that repeat on every line of a split order.

    Adding them up would count an order's total once per item, so they must
    not be suggested as the line amount when the items carry their own value.
    """
    def has_word(name: str, words: tuple) -> bool:
        return any(word in name.lower() for word in words)

    item_columns = [column for column in frame.columns if column.startswith("item.")]
    if not any(has_word(column, ITEM_VALUE_WORDS) for column in item_columns):
        return []
    return [column for column in frame.columns if not column.startswith("item.") and has_word(column, MONEY_WORDS)]


def _table_kind(config: dict, response, url: str) -> bool:
    chosen = config.get("format") or "auto"
    if chosen != "auto":
        return chosen == "csv"
    if Path(urlsplit(url).path).suffix.lower() in TABLE_EXTENSIONS:
        return True
    content_type = response.headers.get("content-type", "").lower()
    if "json" in content_type:
        return False
    if any(word in content_type for word in ("csv", "spreadsheet", "excel", "tab-separated")):
        return True
    return not response.text.lstrip()[:1] in {"[", "{"}


def _read_table(response, url: str, host: str | None) -> pd.DataFrame:
    if response.content.lstrip()[:15].lower().startswith((b"<!doctype html", b"<html")):
        raise ConnectorError(f"'{host}' answered with a web page, not data. Use the address of the export or API, not of the shop page.")
    extension = Path(urlsplit(url).path).suffix.lower()
    if extension not in TABLE_EXTENSIONS:
        extension = ".xlsx" if "spreadsheet" in response.headers.get("content-type", "").lower() else ".csv"
    from app.services.data_store import data_loading

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"download{extension}"
        path.write_bytes(response.content)
        try:
            return data_loading.read_table(path)
        except Exception:  # noqa: BLE001 - any parser failure is reported to the user
            raise ConnectorError("The downloaded file could not be read as a table.") from None


def fetch(config: dict, fetcher: Fetcher) -> FetchResult:
    url = address(config["url"])
    host = urlsplit(url).hostname
    headers, auth = credentials(config)
    source = f"{host}{urlsplit(url).path}".rstrip("/")

    response = fetcher.get(url, headers=headers, auth=auth)
    if _table_kind(config, response, url):
        frame = _read_table(response, url, host)
        return FetchResult(frame=frame, source=source, name=host or "Website", notes=[f"{len(frame):,} rows downloaded from {host}."])

    records: list[dict] = []
    page_param = config.get("page_param") or ""
    page_number, previous, pages = 1, None, 0
    for _ in range(fetcher.max_pages):
        payload = parse_json(response, host)
        page = find_records(payload, config.get("records_path") or "")
        pages += 1
        if not page or page == previous:          # an API that ignores the page number repeats itself
            break
        records.extend(page)
        previous = page
        if len(records) > MAX_ROWS:
            raise ConnectorError("The address returns more than two million orders. Use an address that limits the period.")
        following = next_link(response) or body_next(payload)
        if following:
            following = urljoin(str(response.url), following)
            if urlsplit(following).hostname != host:
                break                                 # credentials are not sent to another site
            response = fetcher.get(following, headers=headers, auth=auth)
        elif page_param:
            page_number += 1
            response = fetcher.get(url, params={page_param: page_number}, headers=headers, auth=auth)
        else:
            break

    if not records:
        raise ConnectorError("The address answered, but no list of orders was found in it.")
    frame, split_on = to_frame(records)
    frame = tidy_timestamps(frame)
    notes = [f"{len(records):,} records read from {host} in {pages} request{'s' if pages != 1 else ''}."]
    excluded = []
    if split_on:
        notes.append(f"Each order was split into one row per entry of its '{split_on}' list ({len(frame):,} rows); those columns start with 'item.'.")
        excluded = repeated_money_columns(frame)
        if excluded:
            notes.append("Order-level totals repeat on every row of an order, so they are not suggested as the line amount.")
    # An order's own "id" is too short a name for the automatic detection to trust.
    order_id = next((name for name in ("order_id", "order_number", "number", "id") if name in frame.columns), None)
    return FetchResult(
        frame=frame, source=source, name=host or "Website", detect_exclude=excluded, notes=notes,
        hints={"order_id": order_id} if order_id else {},
    )


CONNECTOR = Connector(
    key="url",
    name="Any website (URL)",
    description="An address that returns your orders as JSON or as a CSV / Excel file: a custom shop's API, another platform's export link, a report.",
    fields=(
        ConfigField("url", "Address", required=True, placeholder="https://shop.example.com/api/orders"),
        ConfigField("format", "The address returns", kind="select", default="auto",
                    options=(("auto", "Detect automatically"), ("json", "JSON"), ("csv", "A CSV or Excel file"))),
        ConfigField("auth", "Sign-in", kind="select", default="none",
                    options=(("none", "None (public address)"), ("bearer", "Bearer token"),
                             ("header", "API key in a header"), ("basic", "User name and password"))),
        ConfigField("header_name", "Header name", placeholder="X-API-Key", help="Only for 'API key in a header'."),
        ConfigField("username", "User name", help="Only for 'User name and password'."),
        ConfigField("token", "Token, key or password", kind="secret"),
        ConfigField("records_path", "Where the orders are", placeholder="data.orders",
                    help="Optional, for JSON: the entry that holds the list. Found automatically when empty."),
        ConfigField("page_param", "Page parameter", placeholder="page",
                    help="Optional, for JSON split over pages numbered from 1. 'Next page' links are followed automatically."),
    ),
    fetch=fetch,
    summary=lambda config: f"{urlsplit(address(config['url'])).hostname}{urlsplit(address(config['url'])).path}".rstrip("/"),
)
