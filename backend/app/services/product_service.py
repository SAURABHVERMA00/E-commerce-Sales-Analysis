"""Product analytics: rankings, performance table, categories and sizes."""

import numpy as np
import pandas as pd

from app.services.analytics_service import filters_payload
from app.services.data_store import AnalyticsView, sales_analysis
from app.services.serialization import to_records

PRODUCT_COLUMNS = {
    "Rank": "rank", "Style": "product_code", "Product": "product", "Category": "category", "UnitsSold": "units_sold",
    "UnitsReturned": "units_returned", "NetUnits": "net_units", "GrossRevenue": "gross_revenue",
    "ReturnValue": "returns_value", "NetRevenue": "net_revenue", "NetRevenuePct": "revenue_share_pct",
    "CumulativeRevenuePct": "cumulative_revenue_share_pct", "Orders": "orders", "Sizes": "sizes",
    "AvgUnitPrice": "avg_unit_price",
}

# API sort keys -> DataFrame columns.
SORT_COLUMNS = {
    "revenue": "NetRevenue",
    "quantity": "NetUnits",
    "orders": "Orders",
    "avg_unit_price": "AvgUnitPrice",
    "returns": "ReturnValue",
    "product": "Product",
    "category": "Category",
}
CURVE_POINTS = 60
MAX_VARIANTS = 15


def top_products(view: AnalyticsView, sort_by: str, limit: int) -> dict:
    payload = {"filters": filters_payload(view), "sort_by": sort_by}
    if view.is_empty:
        return payload | {"products": []}
    top = view.products.nlargest(limit, SORT_COLUMNS[sort_by])
    return payload | {"products": to_records(top, PRODUCT_COLUMNS)}


def _summary(products: pd.DataFrame) -> dict:
    headlines = sales_analysis.pareto_headlines(products)
    return {
        "total_products": len(products),
        "total_net_revenue": float(products["NetRevenue"].sum()),
        "top20_count": headlines["top_count"],
        "top20_revenue_share_pct": headlines["top_revenue_pct"],
        "products_for_80pct_revenue": headlines["count_for_target"],
        "products_for_80pct_revenue_share_pct": headlines["pct_for_target"],
    }


def _contribution_curve(products: pd.DataFrame) -> list[dict]:
    """A light sample of the cumulative revenue curve (enough points to draw it)."""
    positions = np.unique(np.linspace(0, len(products) - 1, CURVE_POINTS).round().astype(int))
    curve = [{"product_pct": 0.0, "revenue_pct": 0.0}]
    curve += [
        {
            "product_pct": (position + 1) / len(products) * 100,
            "revenue_pct": float(products["CumulativeRevenuePct"].iloc[position]),
        }
        for position in positions
    ]
    return curve


def product_performance(
    view: AnalyticsView, sort_by: str, order: str, limit: int, offset: int, search: str | None, category: str | None
) -> dict:
    payload = {
        "filters": filters_payload(view), "limit": limit, "offset": offset, "sort_by": sort_by, "order": order,
        "category": category,
    }
    if view.is_empty:
        return payload | {"total": 0, "summary": None, "contribution_curve": [], "products": []}

    products = view.products
    matching = products
    if category:
        matching = matching.loc[matching["Category"] == category]
    if search:
        term = search.strip()
        mask = (
            matching["Product"].str.contains(term, case=False, regex=False)
            | matching["Style"].str.contains(term, case=False, regex=False)
        )
        matching = matching.loc[mask]

    ordered = matching.sort_values(SORT_COLUMNS[sort_by], ascending=(order == "asc"), kind="stable")
    page = ordered.iloc[offset: offset + limit]
    return payload | {
        "total": len(matching),
        "summary": _summary(products),
        "contribution_curve": _contribution_curve(products),
        "products": to_records(page, PRODUCT_COLUMNS),
    }


def category_breakdown(view: AnalyticsView) -> dict:
    payload = {"filters": filters_payload(view)}
    if view.is_empty:
        return payload | {"categories": [], "variants": []}

    categories = view.categories.copy()
    # Return rates leave out channels that do not record returns (see sales_analysis).
    recorded = sales_analysis.returns_by(view.sales, view.returns, "Category", view.silent_channels).set_index("Category")
    categories["RecordedReturnRatePct"] = categories["Category"].map(recorded["ReturnRatePct"])
    sizes = sales_analysis.size_summary(view.sales, view.returns)
    if len(sizes) > MAX_VARIANTS:
        sizes = sizes.nlargest(MAX_VARIANTS, "UnitsSold")
    return payload | {
        "categories": to_records(categories, {
            "Category": "category", "GrossRevenue": "gross_revenue", "NetRevenue": "net_revenue",
            "NetRevenuePct": "revenue_share_pct", "UnitsSold": "units_sold", "Orders": "orders",
            "Products": "products", "AvgUnitPrice": "avg_unit_price",
            "CancellationRatePct": "cancellation_rate_pct", "RecordedReturnRatePct": "recorded_return_rate_pct",
        }),
        "variants": to_records(sizes, {
            "Size": "variant", "UnitsSold": "units_sold", "UnitsPct": "units_share_pct", "NetRevenue": "net_revenue",
            "NetRevenuePct": "revenue_share_pct",
        }),
    }
