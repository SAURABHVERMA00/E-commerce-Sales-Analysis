"""Loading the raw dataset and describing its structure."""

import csv
from pathlib import Path

import pandas as pd

DATASET_URL = "https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data"
DATASET_FILE = "Amazon Sale Report.csv"
DEFAULT_DATA_PATH = Path(__file__).resolve().parents[1] / "dataset" / DATASET_FILE

# What each raw column means, and whether the analysis uses it.
DATA_DICTIONARY = {
    "index": "Row number from the export. Not used.",
    "Order ID": "Amazon order number. One order can have several lines (one per product).",
    "Date": "Order date (month-day-year). There is no time of day.",
    "Status": "Latest order status: Shipped, Delivered, Cancelled, Returned, Pending ...",
    "Fulfilment": "Who ships the order: Amazon (from an Amazon warehouse) or Merchant (the seller).",
    "Sales Channel ": "Amazon.in for almost every row. Not used.",
    "ship-service-level": "Delivery speed. Expedited is Amazon fulfilment and Standard is merchant, so it adds nothing. Not used.",
    "Style": "The seller's design code. One style is sold in several sizes. Used as the product.",
    "SKU": "Stock keeping unit: style + colour + size.",
    "Category": "Product type: Set, Kurta, Western Dress, Top ...",
    "Size": "Garment size: XS to 6XL, or Free.",
    "ASIN": "Amazon's own product identifier. Not used (SKU carries the same information).",
    "Courier Status": "Courier's status. Overlaps with Status, so it is not used.",
    "Qty": "Units on the line. 0 on most cancelled lines.",
    "currency": "INR on every row that has an amount. Not used.",
    "Amount": "Value of the line in Indian rupees. Missing on many cancelled lines.",
    "ship-city": "Delivery city, as typed by the buyer (inconsistent spelling).",
    "ship-state": "Delivery state or union territory (inconsistent spelling and case).",
    "ship-postal-code": "Delivery PIN code. Not used.",
    "ship-country": "IN on every row. Not used.",
    "promotion-ids": "Promotions applied. Filled in only once a line ships, so it cannot be compared fairly. Not used.",
    "B2B": "True when the buyer is a business customer.",
    "fulfilled-by": "'Easy Ship' on merchant-fulfilled rows. Duplicates Fulfilment, so it is not used.",
    "Unnamed: 22": "Unlabelled column in the export. Not used.",
}


def load_raw_data(path=DEFAULT_DATA_PATH):
    """Read the raw CSV file exactly as it was exported."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found at '{path}'. Download it from {DATASET_URL}, unzip it and "
            f"place '{DATASET_FILE}' in the dataset/ folder."
        )
    # low_memory=False reads the whole file before choosing column types, which
    # avoids mixed-type warnings on the sparsely filled columns.
    return pd.read_csv(path, low_memory=False)


def missing_value_report(df):
    """Missing values per column, as a count and a percentage of all rows."""
    missing = df.isna().sum()
    report = pd.DataFrame({"missing_rows": missing, "missing_pct": (missing / len(df) * 100).round(2)})
    return report[report["missing_rows"] > 0].sort_values("missing_rows", ascending=False)


def duplicate_report(df):
    """How many rows are exact copies of an earlier row (ignoring the row number)."""
    columns = [column for column in df.columns if column != "index"]
    duplicates = int(df.duplicated(subset=columns, keep="first").sum())
    return pd.Series(
        {"total_rows": len(df), "exact_duplicate_rows": duplicates, "duplicate_pct": round(duplicates / len(df) * 100, 3)}
    )


def data_dictionary_table(df):
    """The data dictionary next to each column's type and an example value."""
    rows = []
    for column in df.columns:
        non_null = df[column].dropna()
        rows.append(
            {
                "column": column,
                "dtype": str(df[column].dtype),
                "example": non_null.iloc[0] if len(non_null) else None,
                "meaning": DATA_DICTIONARY.get(column, ""),
            }
        )
    return pd.DataFrame(rows).set_index("column")


READERS = {".csv": "csv", ".txt": "csv", ".tsv": "csv", ".xlsx": "excel"}
SEPARATORS = ",;\t|"


def _separator(path, encoding):
    """The column separator of a text file, judged from its first lines."""
    with open(path, encoding=encoding, newline="") as handle:
        sample = handle.read(64 * 1024)
    try:
        return csv.Sniffer().sniff(sample, delimiters=SEPARATORS).delimiter
    except csv.Error:
        return ","


def read_table(path):
    """Read any supported sales file (CSV, TSV or Excel .xlsx) into a DataFrame.

    For text files the separator (comma, semicolon, tab or |) is detected, and
    Latin-1 is tried when the file is not valid UTF-8.
    """
    path = Path(path)
    kind = READERS.get(path.suffix.lower())
    if kind is None:
        raise ValueError(f"Unsupported file type '{path.suffix}'. Use one of: {', '.join(READERS)}.")
    if kind == "excel":
        return pd.read_excel(path)
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, sep=_separator(path, encoding), encoding=encoding, low_memory=False)
        except UnicodeDecodeError:
            continue
    raise ValueError("The file could not be read as text.")
