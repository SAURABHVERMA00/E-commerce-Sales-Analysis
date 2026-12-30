"""Cleaning, record classification and feature engineering.

The key idea: we never silently delete rows. Every raw row is given a
`RecordType` label, and the labels decide which analysis the row belongs to:

    sale          a line that was billed (shipped or on its way)   -> sales dataset
    returned      a billed line whose status says it came back     -> sales dataset AND returns dataset
    refund        a line with a negative quantity or amount        -> returns dataset
    cancelled     a line cancelled before shipping                 -> cancellations dataset
    no_value      a line with no quantity or no amount             -> excluded, but counted
    invalid_date  a line whose date cannot be read                 -> excluded, but counted

Which raw column holds the date, the amount and so on comes from a dataset
profile (see dataset_profile.py), so the same code cleans any sales file.
Without a profile, the bundled Amazon India sale report is assumed.
"""

import numpy as np
import pandas as pd

from src.dataset_profile import (
    AMAZON_PROFILE,
    BUSINESS,
    CANCELLED_GROUP,
    CONSUMER,
    DEFAULTS,
    FIELD_BY_KEY,
    RETURN_GROUPS,
    STATUS_GROUP_ORDER,  # noqa: F401  (re-exported for the analysis code)
    Profile,
    parse_dates,
    to_number,
)

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Kept under their old names for the notebook, which shows them to the reader.
STATUS_GROUPS = AMAZON_PROFILE.status_groups
STATE_ALIASES = AMAZON_PROFILE.region_aliases
CITY_ALIASES = AMAZON_PROFILE.city_aliases

SIZE_ORDER = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "3XL", "4XL", "5XL", "6XL", "Free"]

TEXT_COLUMNS = ["OrderID", "Status", "Fulfilment", "Style", "SKU", "Category", "Size", "City", "State", "CustomerType", "Product"]
BILLED_TYPES = ["sale", "returned"]
EXCLUDED_TYPES = ["no_value", "invalid_date"]


def _text(raw, profile, key):
    """A raw column as trimmed text, or None when the file has no column for the role."""
    column = profile.columns.get(key)
    if not column:
        return None
    return raw[column].astype("string").str.strip().replace("", pd.NA)


def _place(values, default, title_case, aliases):
    """Tidy names typed by people: trim, optionally title-case, apply known corrections.

    Spellings that differ only by letter case ('delhi', 'DELHI') are merged
    into the most common one, and longer names written entirely in capitals
    or lower case are title-cased ('MAHARASHTRA' -> 'Maharashtra'; 'USA' stays).
    """
    if values is None:
        return default
    if title_case:
        values = values.str.title()
    else:
        folded = values.str.casefold()
        most_common = values.groupby(folded).agg(lambda group: group.mode().iat[0])
        values = folded.map(most_common).astype("string")   # stays text even when every value is missing
        shouting = (values.str.len() > 3) & (values.str.isupper() | values.str.islower())
        values = values.where(~shouting.fillna(False), values.str.title())
    return values.replace(aliases).fillna("Unknown").astype(str)


def _customer_type(raw, profile):
    column = profile.columns.get("customer_type")
    if not column:
        return DEFAULTS["CustomerType"]
    values = raw[column]
    # A true/false column (such as Amazon's B2B flag) becomes readable labels.
    if pd.api.types.is_bool_dtype(values) or set(values.dropna().astype(str).str.lower().unique()) <= {"true", "false"}:
        flags = values.astype(str).str.lower() == "true"
        return np.where(flags, BUSINESS, CONSUMER)
    return values.astype("string").str.strip().fillna("Unknown").astype(str)


def standardize_types(raw, profile=None):
    """Keep the useful columns, rename them and give each a consistent type.

    - The order date is text in the raw file; it becomes a real date.
    - Amounts and quantities become numbers ('₹1,250' -> 1250.0). When the
      file has a unit price but no amount, amount = quantity x unit price.
    - Region and city are typed by buyers, so 'DELHI', 'delhi' and 'New Delhi'
      appear as three places; they are merged.
    - Roles the file has no column for get one constant value, so every
      later step can rely on the same set of columns.
    """
    profile = profile or AMAZON_PROFILE
    df = pd.DataFrame(index=raw.index)

    df["OrderDate"] = parse_dates(raw[profile.columns["order_date"]], profile.date_format)

    quantity = to_number(raw[profile.columns["quantity"]]) if profile.has("quantity") else pd.Series(1.0, index=raw.index)
    quantity = quantity.fillna(0)
    df["Quantity"] = quantity.astype(int) if (quantity % 1 == 0).all() else quantity
    if profile.has("amount"):
        df["Amount"] = to_number(raw[profile.columns["amount"]])
    else:
        df["Amount"] = (quantity * to_number(raw[profile.columns["unit_price"]])).round(2)

    order_id = _text(raw, profile, "order_id")
    # Without an order number, every row is treated as its own order.
    df["OrderID"] = (order_id.fillna("Unknown") if order_id is not None else pd.Series(raw.index, index=raw.index)).astype(str)

    for key in ("status", "channel", "product", "category", "variant"):
        column = FIELD_BY_KEY[key].column
        values = _text(raw, profile, key)
        df[column] = DEFAULTS[column] if values is None else values.fillna("Unknown").astype(str)
    if profile.has("category"):
        df["Category"] = df["Category"].str.title()
    sku = _text(raw, profile, "sku")
    df["SKU"] = df["Style"] if sku is None else sku.fillna(df["Style"]).astype(str)

    df["State"] = _place(_text(raw, profile, "region"), DEFAULTS["State"], profile.title_case_places, profile.region_aliases)
    df["City"] = _place(_text(raw, profile, "city"), DEFAULTS["City"], profile.title_case_places, profile.city_aliases)
    df["CustomerType"] = _customer_type(raw, profile)

    # The name shown for a product: its own name when the file has one,
    # otherwise the category in front of the code ('Kurta JNE3405').
    name = _text(raw, profile, "product_name")
    if name is not None:
        first_name = name.groupby(df["Style"]).transform("first")
        df["Product"] = first_name.fillna(df["Style"]).astype(str)
    elif profile.has("category"):
        df["Product"] = df["Category"] + " " + df["Style"]
    else:
        df["Product"] = df["Style"]
    return df


def classify_records(df, profile=None):
    """Label every row with a StatusGroup and a RecordType.

    np.select checks the conditions top to bottom and uses the first one that
    is True, so the ORDER of the rules matters: a cancelled line with no
    amount is 'cancelled' (rule 2), not 'no_value' (rule 3).
    """
    profile = profile or AMAZON_PROFILE
    df = df.copy()
    if profile.has("status"):
        df["StatusGroup"] = df["Status"].map(profile.status_groups).fillna("Other")
    else:
        df["StatusGroup"] = "Not recorded"

    is_negative = (df["Quantity"] < 0) | (df["Amount"] < 0)
    # A negative amount with no quantity is money given back without goods
    # (a partial refund), so it is a refund, not an empty line.
    has_no_value = ((df["Quantity"] == 0) & ~(df["Amount"] < 0)) | df["Amount"].isna() | (df["Amount"] == 0)
    conditions = [
        df["OrderDate"].isna(),                    # 1. cannot be placed in time
        df["StatusGroup"] == CANCELLED_GROUP,      # 2. cancelled before shipping
        has_no_value,                              # 3. nothing was billed on the line
        is_negative,                               # 4. a refund or credit note
        df["StatusGroup"].isin(RETURN_GROUPS),     # 5. shipped, but the sale was not kept
    ]
    labels = ["invalid_date", "cancelled", "no_value", "refund", "returned"]
    df["RecordType"] = np.select(conditions, labels, default="sale")

    # Refund rows are written as negative quantity, negative amount, or both.
    # Make both negative so they subtract cleanly from sales.
    refund = df["RecordType"] == "refund"
    df.loc[refund, "Quantity"] = -df.loc[refund, "Quantity"].abs()
    df.loc[refund, "Amount"] = -df.loc[refund, "Amount"].abs()
    df.loc[refund, "StatusGroup"] = "Returned"
    return df


def add_features(df):
    """Add the analytical columns used throughout the project."""
    df = df.copy()
    df["Revenue"] = df["Amount"]
    # Lines with quantity 0 (most cancellations) have no meaningful unit price.
    df["UnitPrice"] = df["Amount"] / df["Quantity"].where(df["Quantity"] != 0)

    order_date = df["OrderDate"]
    df["Date"] = order_date.dt.normalize()
    # A monthly Period sorts correctly and keeps the year with the month.
    df["YearMonth"] = order_date.dt.to_period("M")
    df["DayOfWeek"] = pd.Categorical(order_date.dt.day_name(), categories=DAY_ORDER, ordered=True)
    df["IsWeekend"] = order_date.dt.dayofweek >= 5
    return df


def to_returns(returned_lines):
    """Returned lines with Quantity and Revenue made negative.

    Adding these rows to the sales rows gives *net* figures, which is how the
    rest of the project subtracts returns.
    """
    returns = returned_lines.copy()
    returns["Quantity"] = -returns["Quantity"]
    returns["Amount"] = -returns["Amount"]
    returns["Revenue"] = -returns["Revenue"]
    return returns


def split_records(labelled):
    """Split labelled rows into the datasets each analysis uses."""
    record_type = labelled["RecordType"]
    returns = pd.concat([
        to_returns(labelled.loc[record_type == "returned"]),   # the sale is kept; this row takes it back
        labelled.loc[record_type == "refund"],                 # already negative in the file
    ])
    return {
        "sales": labelled.loc[record_type.isin(BILLED_TYPES)].reset_index(drop=True),
        "returns": returns.reset_index(drop=True),
        "cancelled": labelled.loc[record_type == "cancelled"].reset_index(drop=True),
        "excluded": labelled.loc[record_type.isin(EXCLUDED_TYPES)].reset_index(drop=True),
    }


def clean_data(raw, profile=None):
    """Run the full cleaning pipeline.

    Returns a dictionary with:
        sales         every billed line (gross sales), including lines that
                      were later returned
        returns       returned lines and refunds, with negative Quantity and Revenue
        cancelled     lines cancelled before shipping (Amount is often missing)
        excluded      lines with no quantity, no amount or an unreadable date
        cleaning_log  row counts and value at each step, for documentation
    """
    profile = profile or AMAZON_PROFILE
    # Exact duplicates: every column except a row number is the same. One
    # order cannot contain the same line twice with identical details, so
    # these are double exports.
    if profile.remove_duplicates:
        compare_columns = [column for column in raw.columns if column not in profile.ignore_columns]
        is_duplicate = raw.duplicated(subset=compare_columns, keep="first")
    else:
        is_duplicate = pd.Series(False, index=raw.index)

    labelled = add_features(classify_records(standardize_types(raw.loc[~is_duplicate], profile), profile))
    datasets = split_records(labelled)

    record_summary = labelled.groupby("RecordType").agg(rows=("OrderID", "size"), value=("Revenue", "sum"))
    duplicate_row = pd.DataFrame(
        {"rows": [int(is_duplicate.sum())], "value": [np.nan]}, index=["exact_duplicate (removed)"]
    )
    cleaning_log = pd.concat([record_summary, duplicate_row])
    cleaning_log = cleaning_log[cleaning_log["rows"] > 0]
    cleaning_log["pct_of_raw_rows"] = (cleaning_log["rows"] / len(raw) * 100).round(2)
    cleaning_log = cleaning_log.sort_values("rows", ascending=False)
    cleaning_log.index.name = "RecordType"

    return datasets | {"cleaning_log": cleaning_log}


def build_orders(sales):
    """Collapse order lines into one row per order (OrderID).

    An order has one row per product, so order-level questions ("how much is
    a typical order worth?") need the lines added up first.
    """
    return (
        sales.groupby("OrderID")
        .agg(
            State=("State", "first"),
            City=("City", "first"),
            Fulfilment=("Fulfilment", "first"),
            CustomerType=("CustomerType", "first"),
            Date=("Date", "min"),
            YearMonth=("YearMonth", "first"),
            OrderValue=("Revenue", "sum"),
            Items=("Quantity", "sum"),
            Lines=("SKU", "size"),
        )
        .reset_index()
    )
