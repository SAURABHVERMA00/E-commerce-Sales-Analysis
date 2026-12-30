"""WooCommerce: orders from the store's REST API (wc/v3), one row per line item.

Needs the site address and a read-only API key (consumer key and secret) from
WooCommerce → Settings → Advanced → REST API.
"""

from __future__ import annotations

from urllib.parse import urlsplit

import pandas as pd

from app.services.connectors.base import (
    ConfigField, Connector, ConnectorError, Fetcher, FetchResult, number, parse_json, plain_timestamp,
)

PAGE_SIZE = 100
NOT_ORDERS = {"checkout-draft", "auto-draft", "trash"}
COLUMNS = [
    "Order ID", "Order Date", "Status", "Product", "SKU", "Quantity", "Unit Price", "Amount", "City", "Region",
    "Country", "Channel", "Payment Method", "Currency",
]
STATUS_GROUPS = {
    "Completed": "Delivered", "Processing": "Pending", "On hold": "Pending", "Pending": "Pending",
    "Cancelled": "Cancelled", "Failed": "Cancelled", "Refunded": "Returned",
}
REFUND_PRODUCT = "(Partial refund)"


def site_address(value: str, allow_http: bool) -> str:
    address = value.strip().rstrip("/")
    if "://" not in address:
        address = "https://" + address
    parts = urlsplit(address)
    if parts.scheme != "https" and not allow_http:
        # The key and secret travel with every request, so they need an encrypted connection.
        raise ConnectorError("The site address must start with https://, because the API key is sent with every request.")
    return address


def status_label(status: str) -> str:
    return (status or "unknown").replace("-", " ").capitalize()


def order_rows(order: dict) -> list[dict]:
    status = status_label(order.get("status"))
    address = order.get("shipping") or {}
    if not (address.get("city") or address.get("state") or address.get("country")):
        address = order.get("billing") or {}
    shared = {
        "Order ID": order.get("number") or order.get("id"),
        "Order Date": plain_timestamp(order.get("date_created")),
        "Status": status,
        "City": address.get("city") or None,
        "Region": address.get("state") or None,
        "Country": address.get("country") or None,
        "Channel": order.get("created_via") or None,
        "Payment Method": order.get("payment_method_title") or None,
        "Currency": order.get("currency"),
    }
    rows = []
    for item in order.get("line_items") or []:
        quantity = number(item.get("quantity"))
        amount = number(item.get("total"))            # after discounts, before tax
        rows.append(shared | {
            "Product": item.get("name"),
            "SKU": item.get("sku") or None,
            "Quantity": quantity,
            "Unit Price": round(amount / quantity, 2) if quantity else number(item.get("price")),
            "Amount": amount,
        })
    # A fully refunded or cancelled order is handled through its status. A partial
    # refund only carries a total, so it becomes one negative row with no units.
    if STATUS_GROUPS.get(status) not in {"Returned", "Cancelled"}:
        for refund in order.get("refunds") or []:
            total = number(refund.get("total"))
            if total:
                rows.append(shared | {"Product": REFUND_PRODUCT, "SKU": None, "Quantity": 0, "Unit Price": None, "Amount": -abs(total)})
    return rows


def fetch(config: dict, fetcher: Fetcher) -> FetchResult:
    site = site_address(config["site"], fetcher.settings.connector_allow_private_hosts)
    host = urlsplit(site).hostname
    params = {"per_page": PAGE_SIZE, "orderby": "date", "order": "asc"}
    if config.get("since"):
        params["after"] = f"{config['since']}T00:00:00"
    auth = (config["consumer_key"], config["consumer_secret"])

    rows, orders = [], 0
    for page_number in range(1, fetcher.max_pages + 1):
        response = fetcher.get(f"{site}/wp-json/wc/v3/orders", params=params | {"page": page_number}, auth=auth)
        page = parse_json(response, host)
        if not isinstance(page, list):
            raise ConnectorError("The site answered without a list of orders. Check that WooCommerce and its REST API are enabled.")
        for order in page:
            if order.get("status") in NOT_ORDERS:
                continue
            orders += 1
            rows.extend(order_rows(order))
        total_pages = response.headers.get("x-wp-totalpages", "")
        if len(page) < PAGE_SIZE or (total_pages.isdigit() and page_number >= int(total_pages)):
            break
    else:
        raise ConnectorError("The store has more orders than one fetch can hold. Set a 'since' date and try again.")

    frame = pd.DataFrame(rows, columns=COLUMNS)
    currencies = frame["Currency"].dropna()
    groups = dict(STATUS_GROUPS)
    return FetchResult(
        frame=frame,
        source=f"WooCommerce · {host}",
        name=host or "WooCommerce store",
        columns={
            "order_id": "Order ID", "order_date": "Order Date", "status": "Status", "product": "Product", "sku": "SKU",
            "quantity": "Quantity", "amount": "Amount", "city": "City", "region": "Region", "channel": "Channel",
        },
        status_groups=groups,
        currency=currencies.mode().iat[0] if len(currencies) else None,
        labels={"region": "State", "channel": "Created via"},
        notes=[
            f"{orders:,} orders read from WooCommerce. Amounts are after discounts and before tax and shipping.",
            f"A partial refund appears as a '{REFUND_PRODUCT}' row, because WooCommerce lists only its total with the order.",
        ],
    )


CONNECTOR = Connector(
    key="woocommerce",
    name="WooCommerce",
    description="Orders from a WordPress site running WooCommerce, through a read-only REST API key.",
    fields=(
        ConfigField("site", "Site address", required=True, placeholder="https://shop.example.com"),
        ConfigField("consumer_key", "Consumer key", kind="secret", required=True, placeholder="ck_…",
                    help="WooCommerce → Settings → Advanced → REST API → Add key, with Read permission."),
        ConfigField("consumer_secret", "Consumer secret", kind="secret", required=True, placeholder="cs_…"),
        ConfigField("since", "Orders since", kind="date", help="Optional. Leave empty to fetch every order."),
    ),
    fetch=fetch,
    summary=lambda config: urlsplit(site_address(config["site"], True)).hostname or config["site"],
)
