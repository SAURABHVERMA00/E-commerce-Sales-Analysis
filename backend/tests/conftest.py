import os
import tempfile
from pathlib import Path

# The tests upload files and switch datasets. Point the API at throw-away
# folders BEFORE the app is imported, so the dataset you are using in the
# dashboard is never touched. The bundled sample is copied in on start-up.
_SCRATCH = Path(tempfile.mkdtemp(prefix="analytics-tests-"))
os.environ["PROCESSED_DIR"] = str(_SCRATCH / "processed")
os.environ["UPLOADS_DIR"] = str(_SCRATCH / "uploads")
# The simulated stores in test_connectors.py have made-up host names, which the
# address check would otherwise try to look up.
os.environ["CONNECTOR_ALLOW_PRIVATE_HOSTS"] = "true"

import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.main import app  # noqa: E402
from app.services.data_store import AnalyticsView, Filters, data_cleaning  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def notebook_metrics() -> pd.Series:
    """Headline numbers written by the analysis notebook (reports/key_metrics.csv).

    They were produced by a separate run of the analysis, so comparing the API
    against them checks that the platform and the notebook agree.
    """
    path = get_settings().reports_dir / "key_metrics.csv"
    if not path.exists():
        pytest.skip("reports/key_metrics.csv not found; run the notebook to create it")
    return pd.read_csv(path, index_col="metric")["value"]


def raw_rows() -> pd.DataFrame:
    """A tiny hand-made export whose correct answers can be worked out on paper."""
    rows = [
        # order, date (MM-DD-YY), status, fulfilment, style, sku, category, size, qty, amount, city, state, b2b
        ("A1", "04-05-22", "Shipped", "Amazon", "S1", "S1-M", "kurta", "M", 1, 400.0, "MUMBAI", "MAHARASHTRA", False),
        ("A1", "04-05-22", "Shipped", "Amazon", "S2", "S2-L", "Set", "L", 1, 800.0, "MUMBAI", "MAHARASHTRA", False),
        ("A2", "04-20-22", "Shipped - Delivered to Buyer", "Merchant", "S1", "S1-L", "kurta", "L", 2, 800.0, "Bangalore", "karnataka", False),
        ("A3", "05-10-22", "Shipped - Returned to Seller", "Merchant", "S2", "S2-M", "Set", "M", 1, 800.0, "Pune", "Maharashtra", False),
        ("A4", "05-15-22", "Cancelled", "Merchant", "S1", "S1-M", "kurta", "M", 0, None, "New Delhi", "New Delhi", False),
        ("A5", "05-16-22", "Cancelled", "Amazon", "S2", "S2-L", "Set", "L", 1, 800.0, "MUMBAI", "MAHARASHTRA", False),
        ("A6", "06-01-22", "Shipped", "Amazon", "S3", "S3-S", "Top", "S", 1, 300.0, "Jaipur", "Rajshthan", True),
        ("A7", "06-02-22", "Shipped", "Amazon", "S3", "S3-S", "Top", "S", 0, None, "Jaipur", "Rajasthan", False),   # no value: excluded
        ("A1", "04-05-22", "Shipped", "Amazon", "S1", "S1-M", "kurta", "M", 1, 400.0, "MUMBAI", "MAHARASHTRA", False),  # exact duplicate
    ]
    frame = pd.DataFrame(rows, columns=[
        "Order ID", "Date", "Status", "Fulfilment", "Style", "SKU", "Category", "Size", "Qty", "Amount",
        "ship-city", "ship-state", "B2B",
    ])
    frame.insert(0, "index", range(len(frame)))
    return frame


@pytest.fixture()
def cleaned() -> dict[str, pd.DataFrame]:
    return data_cleaning.clean_data(raw_rows())


@pytest.fixture()
def small_view(cleaned) -> AnalyticsView:
    # Seven lines are too few for the API to work out by itself that the
    # "Amazon" channel records no returns, so the test states it.
    return AnalyticsView(
        cleaned["sales"], cleaned["returns"], cleaned["cancelled"], Filters(), silent_channels=("Amazon",)
    )
