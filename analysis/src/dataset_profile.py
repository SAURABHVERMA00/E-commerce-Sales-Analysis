"""Dataset profiles: how the columns of any sales file map onto this project.

The analysis code works on a fixed set of internal columns (OrderID,
OrderDate, Amount, ...). A *profile* says which column of a raw file fills
each of those roles, how to read its dates, and which order statuses mean
"cancelled" or "returned". With a profile, a new file needs no code change.

`suggest_profile` proposes a profile by reading the column names and a
sample of the values; a person confirms or corrects it before it is used.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

import pandas as pd

# --------------------------------------------------------------------------
# Roles a column can play
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class FieldSpec:
    key: str            # name used in a profile
    column: str         # internal column the analysis code reads
    label: str
    description: str
    kind: str           # "date", "number" or "text"
    keywords: tuple     # column names that suggest this role, best first


FIELDS = [
    FieldSpec("order_date", "OrderDate", "Order date", "When the order was placed. Required.", "date",
              ("order date", "date", "invoice date", "invoicedate", "orderdate", "purchase date", "transaction date",
               "created at", "order time", "timestamp")),
    FieldSpec("amount", "Amount", "Line amount", "Money billed on the row. Required unless a unit price is given.",
              "number",
              ("amount", "line total", "total amount", "sales", "revenue", "total", "total price", "net amount",
               "sale amount", "order value", "grand total")),
    FieldSpec("unit_price", "UnitPrice", "Unit price", "Price of one unit. Used as quantity x price when there is no amount column.",
              "number", ("unit price", "unitprice", "price each", "selling price", "price", "rate", "mrp")),
    FieldSpec("quantity", "Quantity", "Quantity", "Units on the row. Every row counts as 1 unit when not given.",
              "number", ("qty", "quantity", "quantity ordered", "units", "units sold", "pcs")),
    FieldSpec("order_id", "OrderID", "Order ID", "Rows with the same ID form one order. Each row is its own order when not given.",
              "text", ("order id", "orderid", "order number", "order no", "invoice no", "invoiceno", "invoice",
                       "invoice id", "transaction id")),
    FieldSpec("product", "Style", "Product", "Product code or name; the unit of every product ranking.", "text",
              ("style", "product id", "productid", "stock code", "stockcode", "product code", "productcode", "item id",
               "product", "product name", "item", "item name", "description", "sku")),
    FieldSpec("product_name", "ProductName", "Product name", "Readable name, when the product column holds a code.",
              "text", ("description", "product name", "item name", "product title", "title", "name")),
    FieldSpec("sku", "SKU", "SKU", "Product plus variant (for example a size).", "text",
              ("sku", "variant id", "barcode")),
    FieldSpec("category", "Category", "Category", "Product group.", "text",
              ("category", "product category", "product line", "productline", "department", "sub category", "type")),
    FieldSpec("variant", "Size", "Variant", "Size, colour or another variant of a product.", "text",
              ("size", "variant", "colour", "color")),
    FieldSpec("region", "State", "Region", "State, country or region of the buyer; becomes the region filter.", "text",
              ("ship state", "state", "region", "country", "ship country", "province", "territory")),
    FieldSpec("city", "City", "City", "City of the buyer.", "text", ("ship city", "city", "town")),
    FieldSpec("channel", "Fulfilment", "Channel", "Sales or fulfilment channel to compare.", "text",
              ("fulfilment", "fulfillment", "channel", "sales channel", "ship mode", "store", "platform",
               "payment method")),
    FieldSpec("status", "Status", "Order status", "Used to find cancelled and returned orders.", "text",
              ("status", "order status", "delivery status")),
    FieldSpec("customer_type", "CustomerType", "Customer type", "Group of buyers to compare, such as business and consumer.",
              "text", ("b2b", "customer type", "customer segment", "segment")),
]
FIELD_BY_KEY = {spec.key: spec for spec in FIELDS}

# Values used when a file has no column for an optional role.
DEFAULTS = {
    "Style": "All products", "Category": "Uncategorised", "Size": "Not provided", "State": "Unknown",
    "City": "Unknown", "Fulfilment": "All orders", "Status": "Not recorded", "CustomerType": "Not provided",
}
BUSINESS = "Business (B2B)"
CONSUMER = "Consumer"

# --------------------------------------------------------------------------
# Order statuses
# --------------------------------------------------------------------------
STATUS_GROUP_ORDER = [
    "Delivered", "Shipped", "In transit", "Pending", "Other", "Not recorded", "Returned", "Lost or damaged", "Cancelled",
]
CANCELLED_GROUP = "Cancelled"
RETURN_GROUPS = ["Returned", "Lost or damaged"]

# Checked top to bottom; the first keyword found decides the group. The order
# matters: "Shipped - Returned to Seller" must be a return, not a shipment.
STATUS_KEYWORDS = [
    ("Cancelled", ("cancel", "void", "abandon")),
    ("Returned", ("return", "refund", "reject", "rto", "chargeback")),
    ("Lost or damaged", ("lost", "damage")),
    ("Pending", ("pending", "waiting", "await", "on hold", "processing", "in process", "shipping", "unshipped", "open", "new")),
    ("In transit", ("transit", "out for", "picked", "dispatch")),
    ("Delivered", ("deliver", "complete", "fulfilled", "closed", "received", "resolved")),
    ("Shipped", ("ship", "sent")),
]


def suggest_status_group(status: str) -> str:
    text = str(status).lower()
    for group, keywords in STATUS_KEYWORDS:
        if any(keyword in text for keyword in keywords):
            return group
    return "Other"


# --------------------------------------------------------------------------
# Profile
# --------------------------------------------------------------------------
CURRENCIES = {
    "INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "AUD": "A$", "CAD": "C$", "AED": "AED ",
    "SGD": "S$", "BRL": "R$", "CNY": "¥", "ZAR": "R",
}
DATE_FORMATS = [
    "%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y/%m/%d", "%d-%m-%Y", "%m-%d-%Y", "%d/%m/%Y",
    "%m/%d/%Y", "%d-%m-%y", "%m-%d-%y", "%d/%m/%y", "%m/%d/%y", "%d/%m/%Y %H:%M", "%m/%d/%Y %H:%M",
    "%d-%m-%Y %H:%M", "%m-%d-%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%m/%d/%Y %H:%M:%S", "%d-%b-%Y", "%d %b %Y",
    "%b %d, %Y", "%d.%m.%Y", "%Y%m%d",
]
ROW_NUMBER_NAMES = {"index", "unnamed 0", "row id", "row number", "s no", "sr no", "sno", "serial no"}


@dataclass
class Profile:
    """Everything needed to turn one raw file into the project's datasets."""

    name: str = "Uploaded dataset"
    source_file: str = ""
    columns: dict = field(default_factory=dict)        # role key -> raw column name
    date_format: str | None = None                      # strptime format, or None to let Pandas work it out
    currency: str = "INR"
    labels: dict = field(default_factory=dict)          # display names for region / channel / variant / product
    status_groups: dict = field(default_factory=dict)   # raw status -> one of STATUS_GROUP_ORDER
    remove_duplicates: bool = True
    ignore_columns: list = field(default_factory=list)  # row numbers etc., ignored when looking for duplicates
    title_case_places: bool = False                     # 'DELHI' and 'delhi' -> 'Delhi'
    region_aliases: dict = field(default_factory=dict)
    city_aliases: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        known = {name for name in cls.__dataclass_fields__}
        return cls(**{key: value for key, value in data.items() if key in known})

    def has(self, key: str) -> bool:
        return bool(self.columns.get(key))

    def label(self, key: str) -> str:
        return self.labels.get(key) or DEFAULT_LABELS[key]

    @property
    def capabilities(self) -> dict:
        """Which optional analyses this dataset supports."""
        return {
            key: self.has(key)
            for key in ("order_id", "quantity", "product", "category", "variant", "region", "city", "channel",
                        "status", "customer_type")
        }

    @property
    def currency_symbol(self) -> str:
        return CURRENCIES.get(self.currency, f"{self.currency} ")


DEFAULT_LABELS = {"region": "Region", "channel": "Channel", "variant": "Variant", "product": "Product", "city": "City"}


def default_labels(columns: dict) -> dict:
    """Display names taken from the file's own column names where they are meaningful."""
    labels = dict(DEFAULT_LABELS)
    region = _normalise(columns.get("region") or "")
    for word in ("state", "country", "province", "territory", "region"):
        if word in region.split():
            labels["region"] = word.title()
            break
    variant = _normalise(columns.get("variant") or "")
    for word in ("size", "colour", "color"):
        if word in variant.split():
            labels["variant"] = word.title()
            break
    channel = _normalise(columns.get("channel") or "")
    if channel:
        labels["channel"] = channel.capitalize()
    return labels


# --------------------------------------------------------------------------
# Reading values
# --------------------------------------------------------------------------
def _normalise(name) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()


def to_number(series: pd.Series) -> pd.Series:
    """Numbers from text such as '₹1,250.50' or '(45.00)'; unreadable values become NaN."""
    if pd.api.types.is_bool_dtype(series):
        return series.astype(float)
    if pd.api.types.is_numeric_dtype(series):
        return series.astype(float)
    text = series.astype("string").str.strip()
    negative = text.str.startswith("(") & text.str.endswith(")")
    cleaned = text.str.replace(r"[^0-9.\-]", "", regex=True)
    numbers = pd.to_numeric(cleaned, errors="coerce")
    return numbers.where(~negative.fillna(False), -numbers).astype(float)


def parse_dates(series: pd.Series, date_format: str | None = None) -> pd.Series:
    """Dates from a raw column; values that cannot be read become NaT."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series).dt.tz_localize(None) if getattr(series.dt, "tz", None) else series
    text = series.astype("string").str.strip()
    if date_format:
        return pd.to_datetime(text, format=date_format, errors="coerce")
    return pd.to_datetime(text, format="mixed", errors="coerce")


def detect_date_format(series: pd.Series, sample_size: int = 2000) -> tuple[str | None, float]:
    """The strptime format that reads the most values, and the share it reads.

    '03-04-2022' can be 3 April or 4 March. When day-first and month-first
    both read every value, the one giving the shorter overall period wins:
    reading the days as months scatters one quarter across a whole year.
    """
    if pd.api.types.is_datetime64_any_dtype(series):
        return None, 1.0
    values = series.dropna().astype("string").str.strip()
    if values.empty:
        return None, 0.0
    sample = values.sample(min(sample_size, len(values)), random_state=0)
    best = (None, 0.0, None)
    for candidate in DATE_FORMATS:
        parsed = pd.to_datetime(sample, format=candidate, errors="coerce")
        share = float(parsed.notna().mean())
        if share == 0:
            continue
        span = parsed.max() - parsed.min()
        if share > best[1] + 1e-9 or (abs(share - best[1]) <= 1e-9 and best[2] is not None and span < best[2]):
            best = (candidate, share, span)
    if best[1] >= 0.9:
        return best[0], best[1]
    fallback = float(pd.to_datetime(sample, format="mixed", errors="coerce").notna().mean())
    return (None, fallback) if fallback > best[1] else (best[0], best[1])


def _looks_numeric(series: pd.Series) -> bool:
    values = series.dropna().head(500)
    return len(values) > 0 and to_number(values).notna().mean() >= 0.8


def _looks_like_dates(series: pd.Series) -> bool:
    return detect_date_format(series.head(500))[1] >= 0.8


# --------------------------------------------------------------------------
# Suggesting a profile
# --------------------------------------------------------------------------
def _score(column: str, keywords: tuple) -> tuple | None:
    """How well a column name fits a role: exact name first, then a keyword inside the name."""
    name = _normalise(column)
    words = f" {name} "
    best = None
    for position, keyword in enumerate(keywords):
        if name == keyword:
            candidate = (2, -position)
        elif f" {keyword} " in words:
            candidate = (1, -position)
        else:
            continue
        if best is None or candidate > best:
            best = candidate
    return best


def suggest_columns(raw: pd.DataFrame) -> dict:
    """Guess which raw column fills each role, using names first and values as a check."""
    chosen: dict = {}
    used: set = set()
    # Roles each column name matches exactly: 'Product Category' is a category,
    # so it must not be taken as the product just because it contains the word.
    exact = {
        column: {spec.key for spec in FIELDS if (_score(column, spec.keywords) or (0,))[0] == 2}
        for column in raw.columns
    }
    for spec in FIELDS:
        candidates = []
        for column in raw.columns:
            if column in used or not raw[column].notna().any():     # an empty column fills no role
                continue
            score = _score(column, spec.keywords)
            if score is None or (score[0] == 1 and exact[column] - {spec.key}):
                continue
            if spec.kind == "number" and not _looks_numeric(raw[column]):
                continue
            if spec.kind == "date" and not _looks_like_dates(raw[column]):
                continue
            candidates.append((score, column))
        if candidates:
            column = max(candidates, key=lambda item: item[0])[1]
            chosen[spec.key] = column
            used.add(column)
    # A product name is only useful beside a separate product code.
    if "product_name" in chosen and "product" not in chosen:
        chosen["product"] = chosen.pop("product_name")
    return chosen


def suggest_currency(raw: pd.DataFrame) -> str | None:
    for column in raw.columns:
        if _normalise(column) in {"currency", "currency code"}:
            values = raw[column].dropna().astype(str).str.upper().str.strip()
            if len(values) and values.mode().iat[0] in CURRENCIES:
                return values.mode().iat[0]
    return None


def status_values(raw: pd.DataFrame, column: str | None, limit: int = 60) -> list[dict]:
    """The distinct statuses in a file, most common first, each with a suggested group."""
    if not column or column not in raw.columns:
        return []
    counts = raw[column].astype("string").str.strip().value_counts().head(limit)
    return [{"value": value, "rows": int(rows), "group": suggest_status_group(value)} for value, rows in counts.items()]


def suggest_profile(raw: pd.DataFrame, filename: str = "") -> Profile:
    columns = suggest_columns(raw)
    date_format = detect_date_format(raw[columns["order_date"]])[0] if "order_date" in columns else None
    ignore = [
        column for column in raw.columns
        if _normalise(column) in ROW_NUMBER_NAMES and raw[column].is_unique
    ]
    name = re.sub(r"\.[A-Za-z0-9]+$", "", filename).strip() or "Uploaded dataset"
    return Profile(
        name=name,
        source_file=filename,
        columns=columns,
        date_format=date_format,
        currency=suggest_currency(raw) or "INR",
        labels=default_labels(columns),
        status_groups={item["value"]: item["group"] for item in status_values(raw, columns.get("status"), limit=500)},
        ignore_columns=ignore,
    )


def validate_profile(raw: pd.DataFrame, profile: Profile) -> list[str]:
    """Problems that would stop the file from being analysed; an empty list means it is usable."""
    problems = []
    for key, column in profile.columns.items():
        if key not in FIELD_BY_KEY:
            problems.append(f"'{key}' is not a known role.")
        elif column and column not in raw.columns:
            problems.append(f"Column '{column}' (chosen as {FIELD_BY_KEY[key].label}) is not in the file.")
    if problems:
        return problems

    chosen = [column for column in profile.columns.values() if column]
    repeated = sorted({column for column in chosen if chosen.count(column) > 1})
    if repeated:
        problems.append(f"Each column can fill one role only; used more than once: {', '.join(repeated)}.")

    if not profile.has("order_date"):
        problems.append("Choose the column that holds the order date.")
    else:
        readable = float(parse_dates(raw[profile.columns["order_date"]].head(5000), profile.date_format).notna().mean())
        if readable < 0.5:
            problems.append(
                f"Only {readable:.0%} of the values in '{profile.columns['order_date']}' can be read as dates"
                + (f" with the format {profile.date_format}." if profile.date_format else ".")
            )
    if not profile.has("amount") and not profile.has("unit_price"):
        problems.append("Choose a column for the line amount, or one for the unit price.")
    for key in ("amount", "unit_price", "quantity"):
        if profile.has(key) and not _looks_numeric(raw[profile.columns[key]]):
            problems.append(f"Column '{profile.columns[key]}' (chosen as {FIELD_BY_KEY[key].label}) does not hold numbers.")
    if profile.currency not in CURRENCIES:
        problems.append(f"Currency '{profile.currency}' is not supported. Use one of: {', '.join(CURRENCIES)}.")
    unknown_groups = sorted(set(profile.status_groups.values()) - set(STATUS_GROUP_ORDER))
    if unknown_groups:
        problems.append(f"Unknown status group(s): {', '.join(unknown_groups)}.")
    return problems


# --------------------------------------------------------------------------
# The bundled sample dataset
# --------------------------------------------------------------------------
AMAZON_PROFILE = Profile(
    name="Amazon India sale report",
    source_file="Amazon Sale Report.csv",
    columns={
        "order_id": "Order ID", "order_date": "Date", "status": "Status", "channel": "Fulfilment",
        "product": "Style", "sku": "SKU", "category": "Category", "variant": "Size", "quantity": "Qty",
        "amount": "Amount", "city": "ship-city", "region": "ship-state", "customer_type": "B2B",
    },
    date_format="%m-%d-%y",
    currency="INR",
    labels={"region": "State", "channel": "Fulfilment channel", "variant": "Size", "product": "Style", "city": "City"},
    status_groups={
        "Shipped": "Shipped",
        "Shipped - Delivered to Buyer": "Delivered",
        "Shipped - Picked Up": "In transit",
        "Shipped - Out for Delivery": "In transit",
        "Pending": "Pending",
        "Pending - Waiting for Pick Up": "Pending",
        "Shipping": "Pending",
        "Shipped - Returned to Seller": "Returned",
        "Shipped - Returning to Seller": "Returned",
        "Shipped - Rejected by Buyer": "Returned",
        "Shipped - Lost in Transit": "Lost or damaged",
        "Shipped - Damaged": "Lost or damaged",
        "Cancelled": "Cancelled",
    },
    ignore_columns=["index"],
    title_case_places=True,
    # State names that are misspelt or abbreviated in the raw data, after
    # title-casing. Found by listing every distinct value (see the notebook).
    region_aliases={
        "New Delhi": "Delhi", "Rajshthan": "Rajasthan", "Rajsthan": "Rajasthan", "Rj": "Rajasthan",
        "Orissa": "Odisha", "Pondicherry": "Puducherry", "Punjab/Mohali/Zirakpur": "Punjab", "Pb": "Punjab",
        "Nl": "Nagaland", "Ar": "Arunachal Pradesh", "Dadra And Nagar": "Dadra and Nagar Haveli", "Apo": "Unknown",
    },
    city_aliases={"Bangalore": "Bengaluru", "Gurgaon": "Gurugram", "Bombay": "Mumbai", "Calcutta": "Kolkata"},
)
