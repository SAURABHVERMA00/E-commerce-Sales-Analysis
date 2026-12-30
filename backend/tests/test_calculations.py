"""Unit tests on a tiny hand-made dataset (see conftest.raw_rows).

Expected values are worked out by hand:
    billed lines   : 400 + 800 + 800 + 800 + 300 = 3,100 gross (5 lines, 6 units)
    returned       : order A3, 800                -> net 2,300
    orders         : A1 (1,200), A2 (800), A3 (800), A6 (300) -> 4
    cancelled      : A4 (no amount), A5 (800)     -> 2 of 7 lines placed
    not counted    : A7 (no quantity or amount) and one exact duplicate
"""

from datetime import date

import pytest

from app.services import analytics_service, fulfilment_service, insight_service, product_service
from app.services.data_store import AnalyticsView, Filters, _apply_filters


def filtered(view: AnalyticsView, filters: Filters) -> AnalyticsView:
    return AnalyticsView(
        _apply_filters(view.sales, filters),
        _apply_filters(view.returns, filters),
        _apply_filters(view.cancelled, filters),
        filters,
        silent_channels=view.silent_channels,
    )


def test_every_raw_row_is_classified(cleaned):
    log = cleaned["cleaning_log"]["rows"]
    assert log.sum() == 9
    assert len(cleaned["sales"]) == 5        # 4 sale lines + 1 returned line
    assert len(cleaned["returns"]) == 1
    assert len(cleaned["cancelled"]) == 2    # kept, not deleted
    assert len(cleaned["excluded"]) == 1
    assert (cleaned["returns"]["Revenue"] < 0).all()
    assert (cleaned["sales"]["Quantity"] > 0).all()


def test_place_names_are_standardised(cleaned):
    assert set(cleaned["sales"]["State"]) == {"Maharashtra", "Karnataka", "Rajasthan"}
    assert "Bengaluru" in set(cleaned["sales"]["City"])
    assert set(cleaned["cancelled"]["State"]) == {"Delhi", "Maharashtra"}
    assert set(cleaned["sales"]["Category"]) == {"Kurta", "Set", "Top"}


def test_overview_revenue_orders_and_rates(small_view):
    overview = analytics_service.overview(small_view)
    assert overview["gross_revenue"] == pytest.approx(3100.0)
    assert overview["returns_value"] == pytest.approx(-800.0)
    assert overview["total_revenue"] == pytest.approx(2300.0)
    assert overview["total_orders"] == 4
    assert overview["order_lines"] == 5
    assert overview["units_sold"] == 6
    assert overview["net_units"] == 5
    assert overview["total_products"] == 3
    assert overview["total_skus"] == 5
    assert overview["total_regions"] == 3
    assert overview["average_order_value"] == pytest.approx(775.0)
    assert overview["median_order_value"] == pytest.approx(800.0)
    assert overview["avg_units_per_order"] == pytest.approx(1.5)
    assert overview["avg_selling_price"] == pytest.approx(3100 / 6)
    assert overview["cancelled_lines"] == 2
    assert overview["cancellation_rate_pct"] == pytest.approx(2 / 7 * 100)
    assert overview["recorded_return_rate_pct"] == pytest.approx(50.0)      # 800 returned of 1,600 merchant sales
    assert overview["business_revenue_pct"] == pytest.approx(300 / 3100 * 100)
    assert overview["revenue_without_return_data_pct"] == pytest.approx(1500 / 3100 * 100)
    assert overview["top_channel"] == "Merchant"
    assert overview["top_channel_revenue_pct"] == pytest.approx(1600 / 3100 * 100)


def test_monthly_sales(small_view):
    months = {row["month"]: row for row in analytics_service.monthly_sales(small_view)["months"]}
    assert list(months) == ["2022-04", "2022-05", "2022-06"]
    assert months["2022-04"]["gross_revenue"] == pytest.approx(2000.0)
    assert months["2022-04"]["orders"] == 2
    assert months["2022-04"]["average_order_value"] == pytest.approx(1000.0)
    assert months["2022-05"]["gross_revenue"] == pytest.approx(800.0)
    assert months["2022-05"]["net_revenue"] == pytest.approx(0.0)           # the only May sale was returned
    assert months["2022-05"]["cancellation_rate_pct"] == pytest.approx(2 / 3 * 100)
    assert months["2022-06"]["net_revenue"] == pytest.approx(300.0)
    assert all(row["is_partial"] for row in months.values())                # 1-2 trading days each
    assert all(row["net_revenue_growth_pct"] is None for row in months.values())


def test_product_ranking_uses_net_revenue(small_view):
    by_revenue = product_service.top_products(small_view, "revenue", 10)["products"]
    # S1: 400 + 800 = 1,200 ; S2: 800 + 800 - 800 = 800 ; S3: 300
    assert [(p["product_code"], p["net_revenue"]) for p in by_revenue] == [("S1", 1200.0), ("S2", 800.0), ("S3", 300.0)]
    assert by_revenue[0]["product"] == "Kurta S1"
    assert by_revenue[0]["net_units"] == 3
    assert by_revenue[1]["net_units"] == 1                                   # 2 sold, 1 returned
    assert by_revenue[0]["sizes"] == 2
    assert sum(p["revenue_share_pct"] for p in by_revenue) == pytest.approx(100.0)
    assert by_revenue[-1]["cumulative_revenue_share_pct"] == pytest.approx(100.0)

    by_quantity = product_service.top_products(small_view, "quantity", 1)["products"]
    assert by_quantity[0]["product_code"] == "S1"


def test_product_search_category_filter_and_pagination(small_view):
    page = product_service.product_performance(small_view, "revenue", "desc", 2, 0, None, None)
    assert page["total"] == 3 and len(page["products"]) == 2
    second_page = product_service.product_performance(small_view, "revenue", "desc", 2, 2, None, None)
    assert [p["product_code"] for p in second_page["products"]] == ["S3"]

    search = product_service.product_performance(small_view, "revenue", "desc", 10, 0, "s2", None)
    assert [p["product_code"] for p in search["products"]] == ["S2"]

    tops = product_service.product_performance(small_view, "revenue", "desc", 10, 0, None, "Top")
    assert [p["product_code"] for p in tops["products"]] == ["S3"]

    ascending = product_service.product_performance(small_view, "revenue", "asc", 10, 0, None, None)
    assert [p["product_code"] for p in ascending["products"]] == ["S3", "S2", "S1"]


def test_categories_and_sizes(small_view):
    breakdown = product_service.category_breakdown(small_view)
    categories = {row["category"]: row for row in breakdown["categories"]}
    assert categories["Kurta"]["net_revenue"] == pytest.approx(1200.0)
    assert categories["Set"]["net_revenue"] == pytest.approx(800.0)
    assert categories["Set"]["cancellation_rate_pct"] == pytest.approx(1 / 3 * 100)
    assert sum(row["revenue_share_pct"] for row in breakdown["categories"]) == pytest.approx(100.0)
    sizes = {row["variant"]: row["units_sold"] for row in breakdown["variants"]}
    assert sizes == {"S": 1, "M": 2, "L": 3}


def test_regions_and_cities(small_view):
    result = analytics_service.region_sales(small_view)
    states = {row["region"]: row for row in result["regions"]}
    assert result["regions"][0]["region"] == "Maharashtra"
    assert states["Maharashtra"]["gross_revenue"] == pytest.approx(2000.0)
    assert states["Maharashtra"]["net_revenue"] == pytest.approx(1200.0)
    assert states["Maharashtra"]["orders"] == 2
    assert states["Maharashtra"]["cancellation_rate_pct"] == pytest.approx(25.0)   # 1 of 4 lines
    assert states["Karnataka"]["net_revenue"] == pytest.approx(800.0)
    assert {row["city"] for row in result["cities"]} == {"Mumbai", "Bengaluru", "Pune", "Jaipur"}


def test_fulfilment_channels_and_statuses(small_view):
    summary = fulfilment_service.fulfilment_summary(small_view)
    assert summary["kpis"]["lines_placed"] == 7
    assert summary["kpis"]["cancelled_lines"] == 2
    assert summary["kpis"]["cancelled_lines_with_value"] == 1
    assert summary["kpis"]["cancelled_value_recorded"] == pytest.approx(800.0)
    assert summary["kpis"]["returned_lines"] == 1

    channels = {row["segment"]: row for row in summary["channels"]}
    assert channels["Amazon"]["gross_revenue"] == pytest.approx(1500.0)
    assert channels["Amazon"]["cancellation_rate_pct"] == pytest.approx(25.0)      # 1 of 4
    assert channels["Amazon"]["return_rate_pct"] is None                           # not recorded in the data
    assert channels["Merchant"]["cancellation_rate_pct"] == pytest.approx(1 / 3 * 100)
    assert channels["Merchant"]["return_rate_pct"] == pytest.approx(50.0)

    statuses = {row["status"]: row["lines"] for row in summary["statuses"]}
    assert statuses["Cancelled"] == 2 and statuses["Returned"] == 1 and statuses["Delivered"] == 1
    assert sum(statuses.values()) == 7


def test_region_and_date_filters(small_view):
    maharashtra = filtered(small_view, Filters(region="Maharashtra"))
    overview = analytics_service.overview(maharashtra)
    assert overview["gross_revenue"] == pytest.approx(2000.0)
    assert overview["total_orders"] == 2
    assert overview["cancellation_rate_pct"] == pytest.approx(25.0)

    april = filtered(small_view, Filters(start_date=date(2022, 4, 1), end_date=date(2022, 4, 30)))
    overview = analytics_service.overview(april)
    assert overview["gross_revenue"] == pytest.approx(2000.0)
    assert overview["returns_value"] == pytest.approx(0.0)
    assert overview["cancelled_lines"] == 0


def test_empty_selection_does_not_fail(small_view):
    empty = filtered(small_view, Filters(start_date=date(2023, 1, 1)))
    assert empty.is_empty
    assert analytics_service.overview(empty)["total_orders"] == 0
    assert analytics_service.monthly_sales(empty)["months"] == []
    assert product_service.top_products(empty, "revenue", 10)["products"] == []
    assert fulfilment_service.fulfilment_summary(empty)["statuses"] == []
    insights = insight_service.build_insights(empty)
    assert insights["insights"] == [] and insights["recommendations"] == []


def test_order_value_distribution_counts_every_order_once(small_view):
    distribution = analytics_service.order_value_distribution(small_view)
    assert sum(bucket["orders"] for bucket in distribution["buckets"]) == 4
    assert sum(bucket["revenue"] for bucket in distribution["buckets"]) == pytest.approx(3100.0)
    assert distribution["median_order_value"] == pytest.approx(800.0)


def test_rules_do_not_fire_without_enough_data(small_view):
    """Seven order lines are far below every threshold.

    The only recommendation left is the data-coverage one (one channel
    carries no return information), which is a fact about the file and
    does not depend on sample size.
    """
    recommendations = insight_service.build_insights(small_view)["recommendations"]
    assert [item["id"] for item in recommendations] == ["missing-return-data"]
