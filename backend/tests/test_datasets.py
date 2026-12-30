"""Uploading a different sales file: column detection, cleaning and the upload API.

The shop below shares nothing with the sample dataset: other column names,
day-first dates, a unit price instead of a line amount, refunds written as
negative quantities, and no status, category or channel column.

Expected values, worked out by hand:
    I1  2 lamps x 10 + 1 chair x 50 =  70
    I2  3 lamps x 10                =  30
    I3  1 chair x 50                =  50
    I4  1 desk x 120                = 120      gross 270, 4 orders, 8 units
    R1  -1 chair x 50               = -50      refund -> net 220
    I5  0 desks                                no quantity -> excluded
"""

import io

import pandas as pd
import pytest

from app.services.data_store import data_cleaning, dataset_profile, sales_analysis

SHOP_CSV = """Invoice,Order Date,Item,Country,Units,Price
I1,05/01/2024,Lamp,France,2,10.0
I1,05/01/2024,Chair,France,1,50.0
I2,20/01/2024,Lamp,Germany,3,10.0
I3,14/02/2024,Chair,Germany,1,50.0
R1,15/02/2024,Chair,Germany,-1,50.0
I4,28/02/2024,Desk,France,1,120.0
I5,29/02/2024,Desk,France,0,120.0
"""
SHOP_MAPPING = {
    "order_id": "Invoice", "order_date": "Order Date", "product": "Item",
    "region": "Country", "quantity": "Units", "unit_price": "Price",
}


def shop_frame() -> pd.DataFrame:
    return pd.read_csv(io.StringIO(SHOP_CSV))


def upload(client, content: str = SHOP_CSV, filename: str = "shop.csv"):
    return client.post("/api/datasets/inspect", files={"file": (filename, content.encode(), "text/csv")})


@pytest.fixture()
def sample_afterwards(client):
    """Whatever a test uploads, the next test starts from the sample dataset again."""
    yield
    assert client.post("/api/datasets/sample").status_code == 200


# ---------------------------------------------------------------- detection

def test_columns_are_detected_from_an_unknown_file():
    suggestion = dataset_profile.suggest_profile(shop_frame(), "shop.csv")
    assert suggestion.columns == SHOP_MAPPING
    assert suggestion.date_format == "%d/%m/%Y"          # 14/02 and 28/02 cannot be month-first
    assert dataset_profile.validate_profile(shop_frame(), suggestion) == []


def test_columns_are_detected_for_the_sample_layout():
    from tests.conftest import raw_rows

    suggestion = dataset_profile.suggest_profile(raw_rows(), "Amazon Sale Report.csv")
    assert suggestion.columns == dataset_profile.AMAZON_PROFILE.columns
    assert suggestion.date_format == "%m-%d-%y"
    assert suggestion.ignore_columns == ["index"]
    assert suggestion.status_groups["Cancelled"] == "Cancelled"
    assert suggestion.status_groups["Shipped - Returned to Seller"] == "Returned"
    assert suggestion.status_groups["Shipped - Delivered to Buyer"] == "Delivered"


def test_a_file_without_a_date_or_an_amount_is_reported_not_guessed():
    raw = shop_frame().drop(columns=["Order Date", "Price"])
    suggestion = dataset_profile.suggest_profile(raw, "shop.csv")
    problems = dataset_profile.validate_profile(raw, suggestion)
    assert "order_date" not in suggestion.columns
    assert len(problems) == 2


def test_separator_is_detected(tmp_path):
    from app.services.data_store import data_loading

    semicolons = tmp_path / "shop.csv"
    semicolons.write_text(SHOP_CSV.replace(",", ";"), encoding="utf-8")
    assert list(data_loading.read_table(semicolons).columns) == list(shop_frame().columns)
    tabs = tmp_path / "shop.tsv"
    tabs.write_text(SHOP_CSV.replace(",", "\t"), encoding="latin-1")
    assert data_loading.read_table(tabs).shape == shop_frame().shape


def test_refund_rows_are_kept_as_returns():
    profile = dataset_profile.suggest_profile(shop_frame(), "shop.csv")
    cleaned = data_cleaning.clean_data(shop_frame(), profile)
    assert cleaned["cleaning_log"]["rows"].sum() == 7                 # every raw row accounted for
    assert cleaned["sales"]["Revenue"].sum() == pytest.approx(270.0)
    assert cleaned["returns"]["Revenue"].sum() == pytest.approx(-50.0)
    assert set(cleaned["returns"]["RecordType"]) == {"refund"}
    assert len(cleaned["cancelled"]) == 0
    assert len(cleaned["excluded"]) == 1
    assert cleaned["sales"]["OrderDate"].min() == pd.Timestamp("2024-01-05")


def test_a_chosen_column_with_no_values_does_not_break_cleaning():
    raw = shop_frame().assign(Town=None, Shop="n/a")
    raw["Shop"] = raw["Shop"].replace("n/a", pd.NA)
    profile = dataset_profile.suggest_profile(shop_frame(), "shop.csv")
    profile.columns |= {"city": "Town", "channel": "Shop", "category": "Town"}
    cleaned = data_cleaning.clean_data(raw, profile)
    assert cleaned["sales"]["Revenue"].sum() == pytest.approx(270.0)
    assert set(cleaned["sales"]["City"]) == {"Unknown"}


def test_channels_without_return_data_need_real_evidence():
    def lines(channel: str, count: int) -> pd.DataFrame:
        return pd.DataFrame({"Fulfilment": [channel] * count, "Revenue": 100.0})

    sales = pd.concat([lines("Own warehouse", 200), lines("Marketplace", 400), lines("Pop-up", 20)])
    returns = lines("Own warehouse", 20)                              # 10% returned where recorded
    # Marketplace: 40 returns expected, none seen -> not recorded. Pop-up: 2 expected -> could be chance.
    assert sales_analysis.channels_without_return_data(sales, returns) == ["Marketplace"]
    # Without any returned line there is nothing to compare against.
    assert sales_analysis.channels_without_return_data(sales, returns.iloc[0:0]) == []


# ---------------------------------------------------------------- upload API

def test_upload_and_activate_switches_every_endpoint(client, sample_afterwards):
    inspected = upload(client)
    assert inspected.status_code == 200
    body = inspected.json()
    assert body["rows"] == 7 and body["problems"] == []
    assert body["suggestion"]["columns"] == SHOP_MAPPING
    assert [column["name"] for column in body["columns"]] == ["Invoice", "Order Date", "Item", "Country", "Units", "Price"]

    # Nothing changes until the mapping is confirmed.
    assert client.get("/api/meta").json()["dataset"]["currency"] == "INR"

    profile = body["suggestion"] | {"name": "Furniture shop", "currency": "EUR"}
    activated = client.post("/api/datasets/activate", json={"upload_id": body["upload_id"], "profile": profile})
    assert activated.status_code == 200
    assert activated.json()["sales_rows"] == 5 and activated.json()["returns_rows"] == 1

    meta = client.get("/api/meta").json()
    assert meta["dataset"]["name"] == "Furniture shop"
    assert meta["dataset"]["currency_symbol"] == "€"
    assert meta["dataset"]["labels"]["region"] == "Country"
    assert meta["regions"] == ["France", "Germany"]
    assert (meta["min_date"], meta["max_date"]) == ("2024-01-05", "2024-02-28")
    capabilities = meta["dataset"]["capabilities"]
    assert capabilities["region"] and capabilities["returns"]
    assert not any(capabilities[key] for key in ("category", "channel", "status", "cancellations", "customer_type", "city"))

    overview = client.get("/api/overview").json()
    assert overview["gross_revenue"] == pytest.approx(270.0)
    assert overview["returns_value"] == pytest.approx(-50.0)
    assert overview["total_revenue"] == pytest.approx(220.0)
    assert overview["total_orders"] == 4
    assert overview["units_sold"] == 8
    assert overview["total_products"] == 3
    assert overview["average_order_value"] == pytest.approx(67.5)

    germany = client.get("/api/overview", params={"region": "Germany"}).json()
    assert germany["total_revenue"] == pytest.approx(30.0)            # 30 + 50 - 50
    assert client.get("/api/overview", params={"region": "Maharashtra"}).status_code == 422

    months = client.get("/api/sales/monthly").json()["months"]
    assert [(m["month"], m["net_revenue"]) for m in months] == [("2024-01", 100.0), ("2024-02", 120.0)]
    top = client.get("/api/products/top", params={"sort_by": "revenue", "limit": 10}).json()["products"]
    assert [(p["product"], p["net_revenue"]) for p in top] == [("Desk", 120.0), ("Chair", 50.0), ("Lamp", 50.0)]

    # Pages without their columns answer with empty tables instead of failing.
    for path in ("/api/sales/regions", "/api/sales/trends", "/api/sales/order-value-distribution",
                 "/api/products/performance", "/api/products/categories", "/api/fulfilment/summary",
                 "/api/fulfilment/cancellations", "/api/insights", "/api/insights/report"):
        assert client.get(path).status_code == 200, path
    assert "€" in client.get("/api/insights/report").text


def test_a_wrong_mapping_is_rejected_and_the_current_data_stays(client, sample_afterwards):
    before = client.get("/api/overview").json()
    body = upload(client).json()

    no_date = body["suggestion"] | {"columns": {key: value for key, value in SHOP_MAPPING.items() if key != "order_date"}}
    response = client.post("/api/datasets/activate", json={"upload_id": body["upload_id"], "profile": no_date})
    assert response.status_code == 422
    assert response.json()["detail"]["problems"]

    text_as_amount = body["suggestion"] | {"columns": SHOP_MAPPING | {"unit_price": "Item"}}
    response = client.post("/api/datasets/activate", json={"upload_id": body["upload_id"], "profile": text_as_amount})
    assert response.status_code == 422

    missing_column = body["suggestion"] | {"columns": SHOP_MAPPING | {"region": "Planet"}}
    response = client.post("/api/datasets/activate", json={"upload_id": body["upload_id"], "profile": missing_column})
    assert response.status_code == 422

    assert client.get("/api/overview").json() == before


def test_unusable_uploads_are_refused(client):
    assert upload(client, "%PDF-1.7", "report.pdf").status_code == 422               # not a table format
    assert upload(client, "just some text", "notes.txt").status_code == 422          # no columns
    assert upload(client, "only_one_column\n1\n2\n", "one.csv").status_code == 422
    unknown = client.post("/api/datasets/activate", json={
        "upload_id": "0" * 32, "profile": {"columns": SHOP_MAPPING},
    })
    assert unknown.status_code == 422
    traversal = client.get("/api/datasets/status-values", params={"upload_id": "../../etc/passwd", "column": "x"})
    assert traversal.status_code == 422


def test_the_sample_dataset_can_be_restored(client, notebook_metrics):
    body = upload(client).json()
    client.post("/api/datasets/activate", json={"upload_id": body["upload_id"], "profile": body["suggestion"]})
    assert client.get("/api/overview").json()["total_orders"] == 4

    restored = client.post("/api/datasets/sample")
    assert restored.status_code == 200
    assert restored.json()["dataset"]["currency"] == "INR"
    assert client.get("/api/overview").json()["total_revenue"] == pytest.approx(notebook_metrics["Net revenue"], abs=0.01)
