"""Loads the active dataset once and serves filtered, cached views of it.

The active dataset is three files in the processed folder:
    order_lines.csv.gz   the cleaned order lines
    cleaning_log.csv     how every raw row was classified
    profile.json         which raw column filled which role, currency, labels

They are written when a file is uploaded (see dataset_service). When the
folder is empty, the bundled sample dataset is copied in.

Each distinct filter combination gets one `AnalyticsView`. A view computes its
tables lazily and remembers them, so repeated requests with the same filters
do no Pandas work at all.
"""

from __future__ import annotations

import json
import shutil
import threading
from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import cached_property, lru_cache
from pathlib import Path

import pandas as pd

from app.core.config import Settings, get_settings

get_settings()  # makes the analysis package importable
from src import data_cleaning, data_loading, dataset_profile, sales_analysis  # noqa: E402
from src.dataset_profile import Profile  # noqa: E402

ORDERS_FILE = "order_lines.csv.gz"
CLEANING_LOG_FILE = "cleaning_log.csv"
PROFILE_FILE = "profile.json"
DATASET_FILES = [ORDERS_FILE, CLEANING_LOG_FILE, PROFILE_FILE]

# Columns saved to disk. Derived features (Revenue, YearMonth, ...) are
# recomputed on load so the file stays small and cannot go stale.
BASE_COLUMNS = [
    "OrderID", "OrderDate", "Status", "StatusGroup", "RecordType", "Fulfilment", "Style", "SKU", "Product",
    "Category", "Size", "Quantity", "Amount", "City", "State", "CustomerType",
]
STORED_RECORD_TYPES = ["sale", "returned", "refund", "cancelled"]


class DataNotAvailableError(RuntimeError):
    """Raised when there is neither an active dataset nor a sample to fall back on."""


class NoSalesError(ValueError):
    """Raised when a file contains no row that counts as a sale."""


def write_dataset(raw: pd.DataFrame, profile: Profile, folder: Path) -> dict:
    """Clean a raw table with its profile and save the result as a dataset folder."""
    cleaned = data_cleaning.clean_data(raw, profile)
    if cleaned["sales"].empty:
        raise NoSalesError(
            "No row in the file counts as a sale. Check the columns chosen for the date and the amount, "
            "and how the statuses are grouped."
        )
    lines = pd.concat([cleaned["sales"], cleaned["returns"].query("RecordType == 'refund'"), cleaned["cancelled"]])
    folder.mkdir(parents=True, exist_ok=True)
    lines[BASE_COLUMNS].to_csv(folder / ORDERS_FILE, index=False)
    cleaned["cleaning_log"].to_csv(folder / CLEANING_LOG_FILE)
    details = profile.to_dict() | {"raw_rows": len(raw), "created_at": datetime.now(timezone.utc).isoformat()}
    (folder / PROFILE_FILE).write_text(json.dumps(details, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"billed_lines": len(cleaned["sales"]), "cancelled_lines": len(cleaned["cancelled"])}


def build_sample_dataset(settings: Settings | None = None) -> dict:
    """Rebuild the bundled sample from the raw Amazon export (a developer task)."""
    settings = settings or get_settings()
    raw_path = settings.resolved_raw_data_path
    if not raw_path.exists():
        raise DataNotAvailableError(
            f"Raw dataset not found at '{raw_path}'. Download it from {data_loading.DATASET_URL} "
            f"and place '{data_loading.DATASET_FILE}' in the analysis/dataset/ folder."
        )
    return write_dataset(data_loading.load_raw_data(raw_path), dataset_profile.AMAZON_PROFILE, settings.sample_dir)


def copy_dataset(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name in DATASET_FILES:
        shutil.copyfile(source / name, target / name)


def has_dataset(folder: Path) -> bool:
    return all((folder / name).exists() for name in DATASET_FILES)


def ensure_active_dataset(settings: Settings) -> None:
    if has_dataset(settings.processed_dir):
        return
    if not has_dataset(settings.sample_dir):
        build_sample_dataset(settings)
    copy_dataset(settings.sample_dir, settings.processed_dir)


def _read_order_lines(path) -> dict[str, pd.DataFrame]:
    frame = pd.read_csv(
        path, dtype=dict.fromkeys([*data_cleaning.TEXT_COLUMNS, "StatusGroup", "RecordType"], str),
        parse_dates=["OrderDate"], keep_default_na=False, na_values={"Amount": [""], "Quantity": [""]},
    )
    return data_cleaning.split_records(data_cleaning.add_features(frame))


class DataStore:
    """The full cleaned dataset, held in memory."""

    def __init__(
        self, sales: pd.DataFrame, returns: pd.DataFrame, cancelled: pd.DataFrame, cleaning_log: pd.DataFrame,
        profile: Profile | None = None, details: dict | None = None,
    ):
        self.sales = sales
        self.returns = returns
        self.cancelled = cancelled
        self.cleaning_log = cleaning_log
        self.profile = profile or dataset_profile.AMAZON_PROFILE
        self.details = details or {}
        self.loaded_at = datetime.now(timezone.utc)
        self.min_date: date = sales["Date"].min().date()
        self.max_date: date = sales["Date"].max().date()
        revenue_by_region = sales.groupby("State")["Revenue"].sum().sort_values(ascending=False)
        self.regions: list[str] = revenue_by_region.index.tolist()
        revenue_by_category = sales.groupby("Category")["Revenue"].sum().sort_values(ascending=False)
        self.categories: list[str] = revenue_by_category.index.tolist()
        # Decided once for the whole dataset, so a filtered view cannot
        # mistake "no returns in this small selection" for "not recorded".
        self.silent_channels: tuple[str, ...] = tuple(sales_analysis.channels_without_return_data(sales, returns))

    @classmethod
    def load(cls, settings: Settings | None = None) -> "DataStore":
        settings = settings or get_settings()
        ensure_active_dataset(settings)
        processed = settings.processed_dir
        datasets = _read_order_lines(processed / ORDERS_FILE)
        details = json.loads((processed / PROFILE_FILE).read_text(encoding="utf-8"))
        return cls(
            sales=datasets["sales"],
            returns=datasets["returns"],
            cancelled=datasets["cancelled"],
            cleaning_log=pd.read_csv(processed / CLEANING_LOG_FILE, index_col=0),
            profile=Profile.from_dict(details),
            details=details,
        )

    @property
    def capabilities(self) -> dict:
        """What this dataset can support; the dashboard hides the rest."""
        return self.profile.capabilities | {
            "returns": not self.returns.empty,
            "cancellations": not self.cancelled.empty,
        }


@dataclass(frozen=True)
class Filters:
    """Validated filter values shared by every analytics endpoint."""

    start_date: date | None = None
    end_date: date | None = None
    region: str | None = None


class AnalyticsView:
    """The dataset after filters, with every derived table computed at most once."""

    def __init__(
        self, sales: pd.DataFrame, returns: pd.DataFrame, cancelled: pd.DataFrame, filters: Filters,
        profile: Profile | None = None, silent_channels: tuple[str, ...] | None = None,
    ):
        self.sales = sales
        self.returns = returns
        self.cancelled = cancelled
        self.filters = filters
        self.profile = profile or dataset_profile.AMAZON_PROFILE
        if silent_channels is None:
            silent_channels = tuple(sales_analysis.channels_without_return_data(sales, returns))
        self.silent_channels = silent_channels

    @property
    def is_empty(self) -> bool:
        return self.sales.empty

    @cached_property
    def orders(self) -> pd.DataFrame:
        return data_cleaning.build_orders(self.sales)

    @cached_property
    def kpis(self) -> pd.Series:
        return sales_analysis.overall_kpis(
            self.sales, self.returns, self.cancelled, self.orders, self.silent_channels
        )["value"]

    @cached_property
    def products(self) -> pd.DataFrame:
        return sales_analysis.product_summary(self.sales, self.returns)

    @cached_property
    def categories(self) -> pd.DataFrame:
        return sales_analysis.category_summary(self.sales, self.returns, self.cancelled)

    @cached_property
    def monthly(self) -> pd.DataFrame:
        return sales_analysis.monthly_summary(self.sales, self.returns, self.cancelled, self.orders)

    @cached_property
    def regions(self) -> pd.DataFrame:
        return sales_analysis.state_summary(self.sales, self.returns, self.cancelled)

    @cached_property
    def channels(self) -> pd.DataFrame:
        return sales_analysis.segment_summary(self.sales, self.returns, self.cancelled, "Fulfilment")


_store: DataStore | None = None
_store_lock = threading.Lock()


def get_store() -> DataStore:
    """Return the in-memory dataset, loading it on first use."""
    global _store
    if _store is None:
        with _store_lock:
            if _store is None:
                _store = DataStore.load()
    return _store


def reload_store() -> DataStore:
    """Re-read the active dataset and drop every cached view."""
    global _store
    with _store_lock:
        _store = DataStore.load()
        _cached_view.cache_clear()
    return _store


def _apply_filters(frame: pd.DataFrame, filters: Filters) -> pd.DataFrame:
    mask = pd.Series(True, index=frame.index)
    if filters.start_date is not None:
        mask &= frame["Date"] >= pd.Timestamp(filters.start_date)
    if filters.end_date is not None:
        mask &= frame["Date"] <= pd.Timestamp(filters.end_date)
    if filters.region is not None:
        mask &= frame["State"] == filters.region
    return frame if mask.all() else frame.loc[mask]


@lru_cache(maxsize=get_settings().view_cache_size)
def _cached_view(filters: Filters) -> AnalyticsView:
    store = get_store()
    return AnalyticsView(
        _apply_filters(store.sales, filters),
        _apply_filters(store.returns, filters),
        _apply_filters(store.cancelled, filters),
        filters,
        store.profile,
        store.silent_channels,
    )


def get_view(filters: Filters) -> AnalyticsView:
    return _cached_view(filters)
