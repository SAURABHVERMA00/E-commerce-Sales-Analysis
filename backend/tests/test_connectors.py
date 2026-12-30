"""Store connectors, run against simulated stores (no test touches the network).

Each simulated store answers in the shape its real API documents, and the
expected figures are worked out by hand:

Shopify (demo-shop.myshopify.com, two pages)
    #1001  2 kurtas x 500 - 100 discount = 900, 1 scarf = 200; later 1 kurta refunded (-450)
    #1002  cancelled                                  -> a cancelled line, not a sale
    #1003  1 kurta = 500
    #1004  test order                                 -> left out
    gross 1,600   returns -450   net 1,150   2 orders

WooCommerce (shop.example.com)
    101 completed   2 mugs 20.00 + 1 tea 5.50 = 25.50
    102 refunded    1 mug 10.00                       -> sold, then returned
    103 processing  2 teas 11.00, partial refund -3.00
    104 cancelled   1 mug                             -> a cancelled line
    105 checkout-draft                                -> left out
    gross 46.50   returns -13.00   net 33.50   3 orders

Any website (api.myshop.test, JSON over two pages, items nested in orders)
    order 1  2 lamps x 10 + 1 chair x 50 = 70
    order 2  1 desk x 120
    gross 190   2 orders
"""

import json
import stat

import httpx
import pytest

from app.core.config import get_settings
from app.services import connection_service
from app.services.connectors import base, generic, shopify, woocommerce
from app.services.connectors.base import ConnectorError, check_url
from tests.test_datasets import SHOP_CSV, SHOP_MAPPING, upload

SHOPIFY_TOKEN = "shpat_secret_token_123"
WOO_KEY, WOO_SECRET = "ck_key_abc", "cs_secret_xyz"
API_TOKEN = "bearer-secret-789"
STATE = {"extra_order": False, "revoked": False, "rate_limited": 0}


def kurta(quantity=1, discount=None, item_id=11):
    item = {"id": item_id, "title": "Blue Kurta", "sku": "BK-M", "variant_title": "M", "vendor": "Loom", "quantity": quantity, "price": "500.00"}
    if discount is None:
        item["total_discount"] = "0.00"          # older orders have no discount_allocations
    else:
        item["discount_allocations"] = [{"amount": discount}]
    return item


PUNE = {"city": "Pune", "province": "Maharashtra", "country": "India"}
SHOPIFY_PAGES = [
    [
        {
            "id": 1, "name": "#1001", "created_at": "2024-03-05T10:00:00+05:30", "cancelled_at": None,
            "financial_status": "partially_refunded", "fulfillment_status": "fulfilled", "currency": "INR",
            "source_name": "web", "shipping_address": PUNE,
            "line_items": [
                kurta(2, "100.00"),
                {"id": 12, "title": "Scarf", "sku": "SC-1", "variant_title": None, "quantity": 1, "price": "200.00", "discount_allocations": []},
            ],
            "refunds": [{"created_at": "2024-03-08T09:00:00+05:30", "refund_line_items": [{"line_item_id": 11, "quantity": 1, "subtotal": "450.00"}]}],
        },
        {
            "id": 2, "name": "#1002", "created_at": "2024-03-06T11:00:00+05:30", "cancelled_at": "2024-03-06T12:00:00+05:30",
            "financial_status": "refunded", "fulfillment_status": None, "currency": "INR", "source_name": "web",
            "shipping_address": PUNE,
            "line_items": [{"id": 21, "title": "Scarf", "sku": "SC-1", "quantity": 1, "price": "200.00", "discount_allocations": []}],
            "refunds": [{"created_at": "2024-03-06T12:00:00+05:30", "refund_line_items": [{"line_item_id": 21, "quantity": 1, "subtotal": "200.00"}]}],
        },
    ],
    [
        {
            "id": 3, "name": "#1003", "created_at": "2024-04-02T15:30:00+05:30", "cancelled_at": None,
            "financial_status": "paid", "fulfillment_status": None, "currency": "INR", "source_name": "pos",
            "shipping_address": None, "billing_address": {"city": "Mumbai", "province": "Maharashtra", "country": "India"},
            "line_items": [kurta(1, item_id=31)], "refunds": [],
        },
        {"id": 4, "name": "#1004", "test": True, "created_at": "2024-04-03T10:00:00+05:30", "currency": "INR", "line_items": [kurta(5, item_id=41)]},
    ],
]
EXTRA_SHOPIFY_ORDER = {
    "id": 5, "name": "#1005", "created_at": "2024-04-10T10:00:00+05:30", "cancelled_at": None, "financial_status": "paid",
    "fulfillment_status": "fulfilled", "currency": "INR", "source_name": "web", "shipping_address": PUNE,
    "line_items": [kurta(2, item_id=51)], "refunds": [],
}

LONDON = {"city": "London", "state": "ENG", "country": "GB"}


def woo_order(number, status, items, refunds=()):
    return {
        "id": number, "number": str(number), "status": status, "currency": "GBP", "date_created": f"2024-05-0{number - 100}T09:00:00",
        "created_via": "checkout", "payment_method_title": "Card", "shipping": LONDON, "billing": LONDON,
        "line_items": [{"name": name, "sku": sku, "quantity": quantity, "total": total, "price": 0} for name, sku, quantity, total in items],
        "refunds": [{"id": index, "reason": "", "total": total} for index, total in enumerate(refunds)],
    }


WOO_ORDERS = [
    woo_order(101, "completed", [("Mug", "MUG", 2, "20.00"), ("Tea", "TEA", 1, "5.50")]),
    woo_order(102, "refunded", [("Mug", "MUG", 1, "10.00")], refunds=["-10.00"]),
    woo_order(103, "processing", [("Tea", "TEA", 2, "11.00")], refunds=["-3.00"]),
    woo_order(104, "cancelled", [("Mug", "MUG", 1, "10.00")]),
    woo_order(105, "checkout-draft", [("Mug", "MUG", 1, "10.00")]),
]

API_PAGES = [
    {"orders": [{"id": 1, "created_at": "2024-06-01T12:00:00Z", "total": 70, "customer": {"country": "Germany"}, "tags": ["new", "web"],
                 "items": [{"title": "Lamp", "quantity": 2, "price": 10.0}, {"title": "Chair", "quantity": 1, "price": 50.0}]}],
     "next": "/orders?page=2"},
    {"orders": [{"id": 2, "created_at": "2024-06-15T08:30:00.000Z", "total": 120, "customer": {"country": "France"}, "tags": [],
                 "items": [{"title": "Desk", "quantity": 1, "price": 120.0}]}],
     "next": None},
]


def simulated_stores(request: httpx.Request) -> httpx.Response:
    host, path = request.url.host, request.url.path
    if host == "demo-shop.myshopify.com" and path.endswith("/orders.json"):
        if request.headers.get("x-shopify-access-token") != SHOPIFY_TOKEN or STATE["revoked"]:
            return httpx.Response(401, json={"errors": "Invalid API key or access token"})
        if STATE["rate_limited"]:
            STATE["rate_limited"] -= 1
            return httpx.Response(429, headers={"Retry-After": "0"})
        if request.url.params.get("page_info") == "second":
            orders = SHOPIFY_PAGES[1] + ([EXTRA_SHOPIFY_ORDER] if STATE["extra_order"] else [])
            return httpx.Response(200, json={"orders": orders})
        assert request.url.params.get("status") == "any"
        link = f'<https://{host}{path}?limit=250&page_info=second>; rel="next"'
        return httpx.Response(200, json={"orders": SHOPIFY_PAGES[0]}, headers={"Link": link})
    if host == "shop.example.com" and path == "/wp-json/wc/v3/orders":
        expected = httpx.BasicAuth(WOO_KEY, WOO_SECRET)._auth_header
        if request.headers.get("authorization") != expected:
            return httpx.Response(401, json={"code": "woocommerce_rest_cannot_view"})
        page = WOO_ORDERS if request.url.params.get("page") == "1" else []
        return httpx.Response(200, json=page, headers={"X-WP-TotalPages": "1"})
    if host == "api.myshop.test" and path == "/orders":
        if request.headers.get("authorization") != f"Bearer {API_TOKEN}":
            return httpx.Response(403, json={"error": "forbidden"})
        return httpx.Response(200, json=API_PAGES[1 if request.url.params.get("page") == "2" else 0])
    if host == "files.myshop.test" and path == "/export.csv":
        return httpx.Response(200, text=SHOP_CSV, headers={"content-type": "text/csv"})
    if host == "www.myshop.test":
        if path == "/moved":
            return httpx.Response(302, headers={"location": "https://elsewhere.test/orders"})
        return httpx.Response(200, text="<!DOCTYPE html><html><body>Welcome to my shop</body></html>", headers={"content-type": "text/html"})
    return httpx.Response(404)


@pytest.fixture(autouse=True)
def stores(monkeypatch):
    monkeypatch.setattr(base, "TRANSPORT", httpx.MockTransport(simulated_stores))
    STATE.update(extra_order=False, revoked=False, rate_limited=0)
    yield
    connection_service.disconnect()


@pytest.fixture()
def sample_afterwards(client):
    yield
    assert client.post("/api/datasets/sample").status_code == 200


def fetch(key: str, config: dict):
    fetcher = base.Fetcher(get_settings())
    try:
        connector = connection_service.CONNECTORS[key]
        return connector.fetch(connector.clean_config(config), fetcher)
    finally:
        fetcher.close()


def connect(client, key: str, config: dict, **changes) -> dict:
    """Fetch, then confirm the suggested mapping, as the Data source page does."""
    fetched = client.post("/api/connectors/fetch", json={"connector": key, "config": config})
    assert fetched.status_code == 200, fetched.text
    body = fetched.json()
    assert body["problems"] == []
    activated = client.post("/api/datasets/activate", json={"upload_id": body["upload_id"], "profile": body["suggestion"] | changes})
    assert activated.status_code == 200, activated.text
    return body


SHOPIFY = {"shop": "https://Demo-Shop.myshopify.com/admin", "token": SHOPIFY_TOKEN}
WOO = {"site": "shop.example.com", "consumer_key": WOO_KEY, "consumer_secret": WOO_SECRET}
API = {"url": "https://api.myshop.test/orders", "auth": "bearer", "token": API_TOKEN}


# ---------------------------------------------------------------- connectors on their own

def test_shopify_orders_become_order_lines():
    result = fetch("shopify", SHOPIFY)
    frame = result.frame
    assert result.source == "Shopify · demo-shop.myshopify.com"
    assert list(frame["Order ID"]) == ["#1001", "#1001", "#1001", "#1002", "#1003"]      # test order #1004 left out
    assert list(frame["Amount"]) == [900.0, 200.0, -450.0, 200.0, 500.0]
    assert list(frame["Quantity"]) == [2, 1, -1, 1, 1]
    assert list(frame["Status"]) == ["Fulfilled", "Fulfilled", "Fulfilled", "Cancelled", "Unfulfilled"]
    assert frame["Order Date"].iat[0] == "2024-03-05 10:00:00"                             # the shop's own clock time
    assert frame["Order Date"].iat[2] == "2024-03-08 09:00:00"                             # a refund is dated when it happened
    assert frame["City"].iat[4] == "Mumbai"                                                # billing address when nothing ships
    assert result.currency == "INR"


def test_woocommerce_orders_become_order_lines():
    result = fetch("woocommerce", WOO)
    frame = result.frame
    assert result.source == "WooCommerce · shop.example.com"
    assert list(frame["Order ID"]) == ["101", "101", "102", "103", "103", "104"]           # the draft is left out
    assert list(frame["Amount"]) == [20.0, 5.5, 10.0, 11.0, -3.0, 10.0]
    assert list(frame["Status"]) == ["Completed", "Completed", "Refunded", "Processing", "Processing", "Cancelled"]
    assert frame["Product"].iat[4] == woocommerce.REFUND_PRODUCT
    assert frame["Unit Price"].iat[0] == 10.0
    assert result.currency == "GBP"


def test_any_json_address_is_paged_and_flattened():
    result = fetch("url", API)
    frame = result.frame
    assert len(frame) == 3                                                                 # 2 orders -> 3 item rows
    assert list(frame["item.title"]) == ["Lamp", "Chair", "Desk"]
    assert list(frame["customer.country"]) == ["Germany", "Germany", "France"]
    assert list(frame["created_at"]) == ["2024-06-01 12:00:00", "2024-06-01 12:00:00", "2024-06-15 08:30:00"]
    assert frame["tags"].iat[0] == "new, web"
    assert result.detect_exclude == ["total"]                                              # the order total repeats per item
    assert result.hints == {"order_id": "id"}


def test_json_shapes():
    orders = [{"id": 1}, {"id": 2}]
    assert generic.find_records(orders) == orders
    assert generic.find_records({"count": 2, "results": orders}) == orders
    assert generic.find_records({"data": {"orders": orders}}) == orders
    assert generic.find_records({"a": {"b": orders}}, "a.b") == orders
    assert generic.find_records({"message": "hello"}) == []
    with pytest.raises(ConnectorError):
        generic.find_records({"data": orders}, "orders")
    assert generic.flatten({"a": {"b": 1}, "c": [1, 2], "d": [{"x": 1}]}) == {"a.b": 1, "c": "1, 2"}
    assert generic.body_next({"links": {"next": "https://x.test/p2"}}) == "https://x.test/p2"
    assert generic.body_next({"next": 2}) is None


def test_problems_are_explained_without_leaking_the_key():
    with pytest.raises(ConnectorError, match="refused the credentials") as error:
        fetch("shopify", SHOPIFY | {"token": "shpat_wrong_token"})
    assert "shpat_wrong_token" not in str(error.value)
    with pytest.raises(ConnectorError, match="refused the credentials"):
        fetch("url", API | {"token": "nope"})
    with pytest.raises(ConnectorError, match="myshopify.com"):
        fetch("shopify", SHOPIFY | {"shop": "my-store.com"})
    with pytest.raises(ConnectorError, match="Fill in"):
        fetch("woocommerce", WOO | {"consumer_secret": ""})
    with pytest.raises(ConnectorError, match="web page"):
        fetch("url", {"url": "https://www.myshop.test/"})
    with pytest.raises(ConnectorError, match="redirects to another address"):
        fetch("url", {"url": "https://www.myshop.test/moved"})
    with pytest.raises(ConnectorError, match="404"):
        fetch("url", {"url": "https://api.myshop.test/nothing"})


def test_a_rate_limited_store_is_retried():
    STATE["rate_limited"] = 2
    assert len(fetch("shopify", SHOPIFY).frame) == 5


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:8000/api/meta", "http://localhost/", "http://10.0.0.5/orders", "http://192.168.1.10/",
    "http://169.254.169.254/latest/meta-data/", "http://[::1]/", "ftp://example.com/orders.csv", "file:///etc/passwd",
    "https://user:password@example.com/orders",
])
def test_local_and_private_addresses_are_refused(url):
    with pytest.raises(ConnectorError):
        check_url(url, allow_private=False)


def test_woocommerce_requires_an_encrypted_connection():
    with pytest.raises(ConnectorError, match="https"):
        woocommerce.site_address("http://shop.example.com", allow_http=False)
    assert woocommerce.site_address("shop.example.com/", allow_http=False) == "https://shop.example.com"
    assert shopify.shop_domain("my-store") == "my-store.myshopify.com"


# ---------------------------------------------------------------- through the API

def test_connectors_are_listed_without_secrets(client):
    connectors = {item["key"]: item for item in client.get("/api/connectors").json()}
    assert set(connectors) == {"shopify", "woocommerce", "url"}
    kinds = {field["key"]: field["kind"] for field in connectors["shopify"]["fields"]}
    assert kinds["token"] == "secret" and kinds["since"] == "date"
    assert client.get("/api/connection").json()["connected"] is False


def test_shopify_connect_then_sync(client, sample_afterwards):
    body = connect(client, "shopify", SHOPIFY)
    assert body["suggestion"]["currency"] == "INR"
    assert body["suggestion"]["status_groups"]["Cancelled"] == "Cancelled"
    assert any("2 orders" not in note and "orders read from Shopify" in note for note in body["notes"])

    overview = client.get("/api/overview").json()
    assert overview["gross_revenue"] == pytest.approx(1600.0)
    assert overview["returns_value"] == pytest.approx(-450.0)
    assert overview["total_revenue"] == pytest.approx(1150.0)
    assert overview["total_orders"] == 2
    assert overview["cancelled_lines"] == 1
    assert client.get("/api/meta").json()["dataset"]["source_file"] == "Shopify · demo-shop.myshopify.com"

    status = client.get("/api/connection")
    assert status.json() | {"connected_at": None, "last_sync_at": None} == {
        "connected": True, "syncing": False, "auto_sync_choices": [0, 15, 60, 360, 1440], "connector": "shopify",
        "connector_name": "Shopify", "source": "demo-shop.myshopify.com", "connected_at": None, "last_sync_at": None,
        "last_sync_status": "ok", "last_error": None, "auto_sync_minutes": 0,
    }
    assert SHOPIFY_TOKEN not in status.text

    # The key is stored for later syncs, in a file only the service account can read.
    saved = get_settings().processed_dir / connection_service.CONNECTION_FILE
    assert json.loads(saved.read_text())["config"]["token"] == SHOPIFY_TOKEN
    assert stat.S_IMODE(saved.stat().st_mode) == 0o600

    # A new order appears in the shop: 2 kurtas = 1,000.
    STATE["extra_order"] = True
    synced = client.post("/api/connection/sync")
    assert synced.status_code == 200
    overview = client.get("/api/overview").json()
    assert overview["gross_revenue"] == pytest.approx(2600.0)
    assert overview["total_orders"] == 3


def test_a_failed_sync_keeps_the_previous_data(client, sample_afterwards):
    connect(client, "shopify", SHOPIFY)
    before = client.get("/api/overview").json()

    STATE["revoked"] = True
    failed = client.post("/api/connection/sync")
    assert failed.status_code == 422
    assert "refused the credentials" in failed.json()["detail"]["problems"][0]
    assert client.get("/api/overview").json() == before
    status = client.get("/api/connection").json()
    assert status["last_sync_status"] == "failed" and "refused" in status["last_error"]

    STATE["revoked"] = False
    assert client.post("/api/connection/sync").status_code == 200
    assert client.get("/api/connection").json()["last_sync_status"] == "ok"


def test_woocommerce_through_the_pipeline(client, sample_afterwards):
    connect(client, "woocommerce", WOO)
    overview = client.get("/api/overview").json()
    assert overview["gross_revenue"] == pytest.approx(46.5)
    assert overview["returns_value"] == pytest.approx(-13.0)
    assert overview["total_revenue"] == pytest.approx(33.5)
    assert overview["total_orders"] == 3
    assert overview["cancelled_lines"] == 1
    assert overview["units_sold"] == 6                       # 2 + 1 + 1 + 2; the partial refund has no quantity
    assert client.get("/api/meta").json()["dataset"]["currency_symbol"] == "£"


def test_any_website_through_the_pipeline(client, sample_afterwards):
    body = connect(client, "url", API, currency="EUR")
    assert body["suggestion"]["columns"] == {
        "order_date": "created_at", "unit_price": "item.price", "quantity": "item.quantity",
        "order_id": "id", "product": "item.title", "region": "customer.country",
    }
    overview = client.get("/api/overview").json()
    assert overview["gross_revenue"] == pytest.approx(190.0)   # not 260: the order totals are not added per item
    assert overview["total_orders"] == 2
    assert client.get("/api/meta").json()["regions"] == ["France", "Germany"]
    assert client.post("/api/connection/sync").status_code == 200
    assert client.get("/api/overview").json()["gross_revenue"] == pytest.approx(190.0)


def test_a_csv_address_works_like_an_upload(client, sample_afterwards):
    body = connect(client, "url", {"url": "files.myshop.test/export.csv"})
    assert body["suggestion"]["columns"] == SHOP_MAPPING
    assert client.get("/api/overview").json()["total_revenue"] == pytest.approx(220.0)


def test_fetch_problems_reach_the_user_and_change_nothing(client):
    before = client.get("/api/overview").json()
    for request in (
        {"connector": "shopify", "config": SHOPIFY | {"token": "wrong"}},
        {"connector": "shopify", "config": {"shop": "demo-shop"}},
        {"connector": "magento", "config": {}},
        {"connector": "url", "config": {"url": "https://www.myshop.test/"}},
    ):
        response = client.post("/api/connectors/fetch", json=request)
        assert response.status_code == 422 and response.json()["detail"]["problems"], request
    assert client.post("/api/connection/sync").status_code == 422          # nothing is connected
    assert client.get("/api/overview").json() == before


def test_automatic_sync_setting_and_timer(client, sample_afterwards):
    from datetime import datetime, timedelta, timezone

    connect(client, "shopify", SHOPIFY)
    assert client.post("/api/connection/auto-sync", json={"minutes": 60}).json()["auto_sync_minutes"] == 60
    assert client.post("/api/connection/auto-sync", json={"minutes": 7}).status_code == 422

    now = datetime.now(timezone.utc)
    hourly = {"auto_sync_minutes": 60, "last_attempt_at": (now - timedelta(minutes=61)).isoformat()}
    assert connection_service.sync_is_due(hourly, now)
    assert not connection_service.sync_is_due(hourly | {"last_attempt_at": (now - timedelta(minutes=10)).isoformat()}, now)
    assert not connection_service.sync_is_due(hourly | {"auto_sync_minutes": 0}, now)
    assert not connection_service.sync_is_due(None, now)


def test_disconnecting_and_replacing_the_data_forget_the_key(client, sample_afterwards):
    saved = get_settings().processed_dir / connection_service.CONNECTION_FILE

    connect(client, "shopify", SHOPIFY)
    assert client.post("/api/connection/disconnect").json()["connected"] is False
    assert not saved.exists()
    assert client.get("/api/overview").json()["total_orders"] == 2          # the data itself stays

    connect(client, "shopify", SHOPIFY)
    uploaded = upload(client).json()                                        # a file replaces the store's data
    client.post("/api/datasets/activate", json={"upload_id": uploaded["upload_id"], "profile": uploaded["suggestion"]})
    assert not saved.exists()

    connect(client, "shopify", SHOPIFY)
    client.post("/api/datasets/sample")
    assert not saved.exists()
