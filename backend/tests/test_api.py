"""API tests against the bundled sample dataset (the Amazon India sale report).

Headline figures are compared with reports/key_metrics.csv, which the analysis
notebook writes, so these tests fail if the API and the notebook ever disagree.
"""

import pytest

RAW_ROWS = 128_975


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_meta_lists_filter_options(client):
    meta = client.get("/api/meta").json()
    assert meta["min_date"] == "2022-03-31"
    assert meta["max_date"] == "2022-06-29"
    assert meta["dataset"]["currency"] == "INR"
    assert meta["dataset"]["labels"]["region"] == "State"
    assert all(meta["dataset"]["capabilities"].values())      # the sample has every optional column
    assert meta["dataset"]["channels_without_return_data"] == ["Amazon"]
    assert meta["regions"][0] == "Maharashtra"
    assert "Unknown" in meta["regions"]
    assert len(meta["categories"]) == 9
    assert sum(row["rows"] for row in meta["data_quality"]) == RAW_ROWS    # every raw row accounted for
    assert meta["sales_rows"] + meta["cancelled_rows"] < RAW_ROWS


def test_overview_matches_notebook(client, notebook_metrics):
    overview = client.get("/api/overview").json()
    pairs = {
        "gross_revenue": "Gross revenue",
        "returns_value": "Returns value",
        "total_revenue": "Net revenue",
        "recorded_return_rate_pct": "Return rate where returns are recorded (%)",
        "total_orders": "Total orders",
        "order_lines": "Order lines billed",
        "units_sold": "Units sold",
        "total_products": "Products sold",
        "total_skus": "SKUs sold",
        "average_order_value": "Average order value (mean)",
        "median_order_value": "Median order value",
        "avg_selling_price": "Average selling price per unit",
        "cancelled_lines": "Cancelled order lines",
        "cancellation_rate_pct": "Cancellation rate (% of order lines)",
        "business_revenue_pct": "Share of gross revenue from business buyers (%)",
        "revenue_without_return_data_pct": "Share of gross revenue without return data (%)",
    }
    for field, metric in pairs.items():
        assert overview[field] == pytest.approx(notebook_metrics[metric], abs=0.01), field
    # Internal consistency.
    assert overview["total_revenue"] == pytest.approx(overview["gross_revenue"] + overview["returns_value"])
    assert overview["average_order_value"] == pytest.approx(overview["gross_revenue"] / overview["total_orders"])


def test_monthly_sales_add_up_to_the_overview(client):
    months = client.get("/api/sales/monthly").json()["months"]
    overview = client.get("/api/overview").json()
    assert [m["month"] for m in months] == ["2022-03", "2022-04", "2022-05", "2022-06"]
    assert sum(m["net_revenue"] for m in months) == pytest.approx(overview["total_revenue"])
    assert sum(m["orders"] for m in months) == overview["total_orders"]
    assert months[0]["is_partial"] is True          # March 2022 has a single trading day
    assert months[1]["net_revenue_growth_pct"] is None   # no growth figure against a partial month
    assert months[2]["net_revenue_growth_pct"] == pytest.approx(
        (months[2]["net_revenue"] / months[1]["net_revenue"] - 1) * 100
    )


def test_region_sales(client):
    result = client.get("/api/sales/regions").json()
    overview = client.get("/api/overview").json()
    states = result["regions"]
    assert states[0]["region"] == "Maharashtra"
    assert sum(s["net_revenue"] for s in states) == pytest.approx(overview["total_revenue"])
    assert sum(s["revenue_share_pct"] for s in states) == pytest.approx(100.0)
    assert sum(s["cancelled_lines"] for s in states) == overview["cancelled_lines"]
    assert len(result["cities"]) == 15
    assert result["cities"][0]["city"] == "Bengaluru"


def test_sales_trends(client):
    trends = client.get("/api/sales/trends").json()
    overview = client.get("/api/overview").json()
    assert len(trends["daily"]) == 91
    assert sum(d["net_revenue"] for d in trends["daily"]) == pytest.approx(overview["total_revenue"])
    assert [d["day"] for d in trends["weekday"]] == [
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    ]
    assert sum(d["trading_days"] for d in trends["weekday"]) == 91
    assert sum(d["revenue_share_pct"] for d in trends["day_type"]) == pytest.approx(100.0)


def test_order_value_distribution(client):
    distribution = client.get("/api/sales/order-value-distribution").json()
    overview = client.get("/api/overview").json()
    assert sum(b["orders"] for b in distribution["buckets"]) == overview["total_orders"]
    assert sum(b["revenue"] for b in distribution["buckets"]) == pytest.approx(overview["gross_revenue"])


def test_top_products_sorting(client):
    by_revenue = client.get("/api/products/top", params={"sort_by": "revenue", "limit": 10}).json()["products"]
    assert len(by_revenue) == 10
    revenues = [p["net_revenue"] for p in by_revenue]
    assert revenues == sorted(revenues, reverse=True)

    by_quantity = client.get("/api/products/top", params={"sort_by": "quantity", "limit": 5}).json()["products"]
    units = [p["net_units"] for p in by_quantity]
    assert len(units) == 5 and units == sorted(units, reverse=True)


def test_product_performance(client, notebook_metrics):
    result = client.get("/api/products/performance", params={"limit": 25}).json()
    assert result["total"] == notebook_metrics["Products sold"]
    assert len(result["products"]) == 25
    summary = result["summary"]
    assert summary["top20_count"] == round(result["total"] * 0.2)
    assert 0 < summary["top20_revenue_share_pct"] <= 100
    assert result["contribution_curve"][0] == {"product_pct": 0.0, "revenue_pct": 0.0}
    assert result["contribution_curve"][-1]["revenue_pct"] == pytest.approx(100.0)

    kurtas = client.get("/api/products/performance", params={"category": "Kurta", "limit": 5}).json()
    assert 0 < kurtas["total"] < result["total"]
    assert {p["category"] for p in kurtas["products"]} == {"Kurta"}

    search = client.get("/api/products/performance", params={"search": "JNE3797"}).json()
    assert search["total"] >= 1 and search["products"][0]["product_code"] == "JNE3797"

    page_two = client.get("/api/products/performance", params={"limit": 25, "offset": 25}).json()
    assert page_two["products"][0]["rank"] == 26


def test_categories_and_sizes(client):
    breakdown = client.get("/api/products/categories").json()
    overview = client.get("/api/overview").json()
    assert len(breakdown["categories"]) == overview["total_categories"]
    assert breakdown["categories"][0]["category"] == "Set"
    assert sum(c["net_revenue"] for c in breakdown["categories"]) == pytest.approx(overview["total_revenue"])
    assert sum(s["units_sold"] for s in breakdown["variants"]) == overview["units_sold"]


def test_fulfilment_summary(client):
    summary = client.get("/api/fulfilment/summary").json()
    overview = client.get("/api/overview").json()
    kpis = summary["kpis"]
    assert kpis["lines_placed"] == kpis["billed_lines"] + kpis["cancelled_lines"]
    assert kpis["cancellation_rate_pct"] == pytest.approx(overview["cancellation_rate_pct"])
    assert sum(s["lines"] for s in summary["statuses"]) == kpis["lines_placed"]

    channels = {c["segment"]: c for c in summary["channels"]}
    assert set(channels) == {"Amazon", "Merchant"}
    assert sum(c["gross_revenue"] for c in channels.values()) == pytest.approx(overview["gross_revenue"])
    assert channels["Amazon"]["return_rate_pct"] is None      # the data has no returns for Amazon-fulfilled orders
    assert channels["Merchant"]["return_rate_pct"] == pytest.approx(overview["recorded_return_rate_pct"])
    assert sum(c["gross_revenue"] for c in summary["customer_types"]) == pytest.approx(overview["gross_revenue"])


def test_cancellations(client):
    result = client.get("/api/fulfilment/cancellations").json()
    overview = client.get("/api/overview").json()
    assert sum(d["cancelled_lines"] for d in result["daily"]) == overview["cancelled_lines"]
    assert sum(c["cancelled_lines"] for c in result["by_category"]) == overview["cancelled_lines"]
    assert sum(s["cancelled_lines"] for s in result["by_region"]) == overview["cancelled_lines"]
    assert sum(r["returns_value"] for r in result["returns_by_category"]) == pytest.approx(overview["returns_value"])


def test_filters_change_the_results(client):
    everything = client.get("/api/overview").json()
    karnataka = client.get("/api/overview", params={"region": "Karnataka"}).json()
    may = client.get("/api/overview", params={"start_date": "2022-05-01", "end_date": "2022-05-31"}).json()
    both = client.get("/api/overview", params={"region": "Karnataka", "start_date": "2022-05-01", "end_date": "2022-05-31"}).json()
    assert karnataka["filters"]["region"] == "Karnataka"
    assert karnataka["total_regions"] == 1
    assert 0 < both["total_revenue"] < karnataka["total_revenue"] < everything["total_revenue"]
    assert both["total_revenue"] < may["total_revenue"]

    months = client.get("/api/sales/monthly", params={"start_date": "2022-05-01", "end_date": "2022-05-31"}).json()["months"]
    assert [m["month"] for m in months] == ["2022-05"]
    assert months[0]["net_revenue"] == pytest.approx(may["total_revenue"])

    regions = client.get("/api/sales/regions", params={"region": "Karnataka"}).json()["regions"]
    assert [r["region"] for r in regions] == ["Karnataka"]


def test_empty_selection_returns_empty_payloads(client):
    params = {"start_date": "2023-01-01", "end_date": "2023-01-31"}
    assert client.get("/api/overview", params=params).json()["total_orders"] == 0
    assert client.get("/api/sales/monthly", params=params).json()["months"] == []
    assert client.get("/api/sales/regions", params=params).json()["regions"] == []
    assert client.get("/api/products/performance", params=params).json()["products"] == []
    assert client.get("/api/fulfilment/summary", params=params).json()["statuses"] == []
    assert client.get("/api/fulfilment/cancellations", params=params).json()["daily"] == []
    insights = client.get("/api/insights", params=params).json()
    assert insights["insights"] == [] and insights["recommendations"] == []


@pytest.mark.parametrize("params", [
    {"start_date": "2022-06-01", "end_date": "2022-05-01"},
    {"region": "Atlantis"},
    {"start_date": "not-a-date"},
])
def test_invalid_filters_are_rejected(client, params):
    assert client.get("/api/overview", params=params).status_code == 422


def test_invalid_sort_limit_and_category_are_rejected(client):
    assert client.get("/api/products/performance", params={"sort_by": "magic"}).status_code == 422
    assert client.get("/api/products/performance", params={"limit": 0}).status_code == 422
    assert client.get("/api/products/performance", params={"category": "Furniture"}).status_code == 422
    assert client.get("/api/products/top", params={"sort_by": "profit"}).status_code == 422


def test_insights_are_calculated_from_the_data(client):
    overview = client.get("/api/overview").json()
    result = client.get("/api/insights").json()
    insights = {item["id"]: item for item in result["insights"]}
    assert f"{overview['total_orders']:,}" in insights["net-revenue"]["description"]
    assert f"{overview['cancellation_rate_pct']:.1f}%" in insights["cancellation-rate"]["value"]
    assert "Maharashtra" in insights["top-region"]["value"] + insights["top-region"]["description"]
    for recommendation in result["recommendations"]:
        assert recommendation["evidence"], recommendation["id"]     # every recommendation cites numbers
        assert recommendation["priority"] in {"High", "Medium", "Low"}

    # A small region has too few order lines for most rules, so fewer recommendations fire.
    small = client.get("/api/insights", params={"region": "Sikkim"}).json()
    assert len(small["recommendations"]) < len(result["recommendations"])


def test_report_download(client):
    response = client.get("/api/insights/report", params={"region": "Kerala"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "attachment" in response.headers["content-disposition"]
    assert "Kerala" in response.text


def test_refresh_reloads_data(client):
    before = client.get("/api/overview").json()
    response = client.post("/api/refresh")
    assert response.status_code == 200
    assert client.get("/api/overview").json() == before


# ---------------------------------------------------------------------------
# Hindi wording of the insights
# ---------------------------------------------------------------------------
def _numbers(text: str) -> list[str]:
    import re
    return sorted(re.findall(r"\d+(?:[,.]\d+)*", text))


def test_hindi_insights_carry_the_same_numbers_as_english(client):
    english = client.get("/api/insights").json()
    hindi = client.get("/api/insights", params={"lang": "hi"}).json()
    assert [item["id"] for item in hindi["insights"]] == [item["id"] for item in english["insights"]]
    assert [item["id"] for item in hindi["recommendations"]] == [item["id"] for item in english["recommendations"]]
    for en, hi in zip(english["insights"], hindi["insights"]):
        assert hi["category"] == en["category"]                      # a key for the dashboard, never translated
        assert _numbers(hi["description"]) == _numbers(en["description"]), en["id"]
        assert _numbers(hi["value"]) == _numbers(en["value"]), en["id"]
        assert any("\u0900" <= char <= "\u097f" for char in hi["title"] + hi["description"]), en["id"]
    for en, hi in zip(english["recommendations"], hindi["recommendations"]):
        assert hi["priority"] == en["priority"]
        assert len(hi["evidence"]) == len(en["evidence"])
        for en_line, hi_line in zip(en["evidence"], hi["evidence"]):
            assert _numbers(hi_line) == _numbers(en_line), en["id"]
        assert any("\u0900" <= char <= "\u097f" for char in hi["title"]), en["id"]
        assert any("\u0900" <= char <= "\u097f" for char in hi["rationale"]), en["id"]


def test_every_insight_sentence_has_hindi_with_the_same_placeholders():
    import ast
    import re
    from pathlib import Path

    from app.services import insight_service, insight_text

    def slots(text: str) -> list[str]:
        return sorted(re.findall(r"\{(\w+)\}", text))

    for english, hindi in insight_text.HI.items():
        assert slots(english) == slots(hindi), english

    # Every sentence passed to say(...) in the service must have a Hindi version.
    tree = ast.parse(Path(insight_service.__file__).read_text(encoding="utf-8"))
    templates = [
        node.args[0].value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "say"
        and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)
    ]
    assert len(templates) > 40
    missing = [template for template in templates if template not in insight_text.HI]
    assert not missing, missing


def test_hindi_report_and_unknown_language(client):
    report = client.get("/api/insights/report", params={"lang": "hi", "region": "Kerala"})
    assert report.status_code == 200
    assert "ई-कॉमर्स विश्लेषण रिपोर्ट" in report.text and "Kerala" in report.text
    assert client.get("/api/insights", params={"lang": "fr"}).status_code == 422
