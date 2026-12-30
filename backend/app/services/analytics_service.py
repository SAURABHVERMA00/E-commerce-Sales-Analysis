"""Overview and sales analytics. Functions take an AnalyticsView and return
dictionaries that match the response schemas; no HTTP concerns live here."""

import numpy as np
import pandas as pd

from app.services.data_store import AnalyticsView, DataStore, sales_analysis
from app.services.serialization import number, share, to_records

PARTIAL_MONTH_TRADING_DAYS = 15
ORDER_VALUE_BANDS = 10
NICE_STEPS = [1, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10]
TOP_CITIES = 15


def filters_payload(view: AnalyticsView) -> dict:
    return {
        "start_date": view.filters.start_date,
        "end_date": view.filters.end_date,
        "region": view.filters.region,
    }


def dataset_payload(store: DataStore) -> dict:
    """What the dashboard needs to know about the active dataset."""
    profile = store.profile
    return {
        "name": profile.name,
        "source_file": profile.source_file,
        "created_at": store.details.get("created_at"),
        "raw_rows": store.details.get("raw_rows"),
        "currency": profile.currency,
        "currency_symbol": profile.currency_symbol,
        "labels": {key: profile.label(key) for key in ("region", "channel", "variant", "product", "city")},
        "capabilities": store.capabilities,
        "columns": profile.columns,
        "channels_without_return_data": list(store.silent_channels),
    }


def meta(store: DataStore) -> dict:
    log = store.cleaning_log.reset_index()
    log.columns = ["record_type", "rows", "value", "pct_of_raw_rows"]
    return {
        "dataset": dataset_payload(store),
        "min_date": store.min_date,
        "max_date": store.max_date,
        "regions": store.regions,
        "categories": store.categories,
        "currency": store.profile.currency,
        "sales_rows": len(store.sales),
        "returns_rows": len(store.returns),
        "cancelled_rows": len(store.cancelled),
        "loaded_at": store.loaded_at,
        "data_quality": to_records(log, {name: name for name in log.columns}),
    }


OVERVIEW_FIELDS = {
    "total_revenue": "Net revenue",
    "gross_revenue": "Gross revenue",
    "returns_value": "Returns value",
    "return_rate_pct": "Return rate (% of gross revenue)",
    "recorded_return_rate_pct": "Return rate where returns are recorded (%)",
    "average_order_value": "Average order value (mean)",
    "median_order_value": "Median order value",
    "avg_units_per_order": "Average units per order",
    "avg_selling_price": "Average selling price per unit",
    "cancellation_rate_pct": "Cancellation rate (% of order lines)",
    "business_revenue_pct": "Share of gross revenue from business buyers (%)",
    "revenue_without_return_data_pct": "Share of gross revenue without return data (%)",
}
OVERVIEW_COUNTS = {
    "total_orders": "Total orders",
    "order_lines": "Order lines billed",
    "units_sold": "Units sold",
    "net_units": "Net units after returns",
    "total_products": "Products sold",
    "total_skus": "SKUs sold",
    "total_categories": "Categories",
    "total_regions": "Regions",
    "cancelled_lines": "Cancelled order lines",
}


def overview(view: AnalyticsView) -> dict:
    payload = {"filters": filters_payload(view)}
    if view.is_empty:
        # Cancellations can exist even when nothing was billed.
        empty = dict.fromkeys([*OVERVIEW_FIELDS, *OVERVIEW_COUNTS], 0)
        empty["cancelled_lines"] = len(view.cancelled)
        empty["cancellation_rate_pct"] = 100.0 if len(view.cancelled) else 0.0
        return payload | empty | {"top_channel": None, "top_channel_revenue_pct": 0.0}

    kpis = view.kpis
    top_channel = view.channels.iloc[0]
    return (
        payload
        | {field: number(kpis[label]) for field, label in OVERVIEW_FIELDS.items()}
        | {field: int(kpis[label]) for field, label in OVERVIEW_COUNTS.items()}
        | {"top_channel": top_channel["Fulfilment"], "top_channel_revenue_pct": number(top_channel["RevenuePct"])}
    )


def monthly_frame(view: AnalyticsView) -> pd.DataFrame:
    """Monthly table with display columns added (shared with the insights service)."""
    monthly = view.monthly.copy()
    monthly["Label"] = monthly["YearMonth"].dt.strftime("%b %Y")
    monthly["IsPartial"] = monthly["TradingDays"] < PARTIAL_MONTH_TRADING_DAYS
    # Growth from or to a partial month compares unlike periods, so it is blanked.
    unreliable = monthly["IsPartial"] | monthly["IsPartial"].shift(1, fill_value=False)
    monthly.loc[unreliable, "NetRevenueGrowthPct"] = np.nan
    return monthly


def monthly_sales(view: AnalyticsView) -> dict:
    if view.is_empty:
        return {"filters": filters_payload(view), "months": []}
    columns = {
        "YearMonth": "month", "Label": "label", "GrossRevenue": "gross_revenue", "ReturnValue": "returns_value",
        "NetRevenue": "net_revenue", "Orders": "orders", "AvgOrderValue": "average_order_value",
        "MedianOrderValue": "median_order_value", "TradingDays": "trading_days", "IsPartial": "is_partial",
        "RevenuePerDay": "revenue_per_day", "CancellationRatePct": "cancellation_rate_pct",
        "NetRevenueGrowthPct": "net_revenue_growth_pct",
    }
    return {"filters": filters_payload(view), "months": to_records(monthly_frame(view), columns)}


def region_sales(view: AnalyticsView) -> dict:
    if view.is_empty:
        return {"filters": filters_payload(view), "regions": [], "cities": []}
    region_columns = {
        "State": "region", "GrossRevenue": "gross_revenue", "NetRevenue": "net_revenue",
        "NetRevenuePct": "revenue_share_pct", "Orders": "orders", "Cities": "cities",
        "AvgOrderValue": "average_order_value", "CancelledLines": "cancelled_lines",
        "CancellationRatePct": "cancellation_rate_pct",
    }
    city_columns = {
        "City": "city", "State": "region", "NetRevenue": "net_revenue", "NetRevenuePct": "revenue_share_pct",
        "Orders": "orders",
    }
    cities = sales_analysis.city_summary(view.sales, view.returns, top=TOP_CITIES)
    return {
        "filters": filters_payload(view),
        "regions": to_records(view.regions, region_columns),
        "cities": to_records(cities, city_columns),
    }


def sales_trends(view: AnalyticsView) -> dict:
    payload = {"filters": filters_payload(view)}
    if view.is_empty:
        return payload | {"daily": [], "weekday": [], "day_type": []}

    return payload | {
        "daily": to_records(sales_analysis.daily_summary(view.sales, view.returns), {
            "Date": "date", "GrossRevenue": "gross_revenue", "NetRevenue": "net_revenue", "Orders": "orders",
            "NetRevenue7DayAvg": "net_revenue_7d_avg",
        }),
        "weekday": to_records(sales_analysis.day_of_week_summary(view.sales), {
            "DayOfWeek": "day", "GrossRevenue": "gross_revenue", "Orders": "orders", "TradingDays": "trading_days",
            "RevenuePerTradingDay": "revenue_per_trading_day", "OrdersPerTradingDay": "orders_per_trading_day",
            "AvgOrderValue": "average_order_value",
        }),
        "day_type": to_records(sales_analysis.weekday_weekend_summary(view.sales), {
            "DayType": "day_type", "GrossRevenue": "gross_revenue", "RevenuePct": "revenue_share_pct",
            "Orders": "orders", "TradingDays": "trading_days", "RevenuePerTradingDay": "revenue_per_trading_day",
            "OrdersPerTradingDay": "orders_per_trading_day", "AvgOrderValue": "average_order_value",
        }),
    }


def order_value_edges(order_values: pd.Series) -> list[float]:
    """Band edges that suit the data: about ten round-numbered bands covering
    95% of orders, plus one open band for the largest orders."""
    upper = float(order_values.quantile(0.95))
    if not np.isfinite(upper) or upper <= 0:
        return [0, 1, np.inf]
    raw_step = upper / ORDER_VALUE_BANDS
    scale = 10 ** np.floor(np.log10(raw_step))
    step = next(nice * scale for nice in NICE_STEPS if nice * scale >= raw_step)
    bands = int(np.ceil(upper / step))
    return [step * position for position in range(bands + 1)] + [np.inf]


def _bucket_label(lower: float, upper: float, symbol: str) -> str:
    if np.isinf(upper):
        return f"{symbol}{lower:,.10g}+"
    return f"{symbol}{lower:,.10g}–{upper:,.10g}"


def order_value_distribution(view: AnalyticsView) -> dict:
    """How many orders (and how much revenue) fall into each order-value band."""
    payload = {"filters": filters_payload(view)}
    if view.is_empty:
        return payload | {"mean_order_value": 0, "median_order_value": 0, "buckets": []}

    order_values = view.orders["OrderValue"]
    # Orders worth less than nothing cannot occur in the sales data; clip guards the lowest band.
    band = pd.cut(order_values.clip(lower=0), bins=order_value_edges(order_values), right=False)
    grouped = order_values.groupby(band, observed=False).agg(["count", "sum"])
    total_orders, total_revenue = grouped["count"].sum(), grouped["sum"].sum()

    buckets = [
        {
            "label": _bucket_label(interval.left, interval.right, view.profile.currency_symbol),
            "lower": float(interval.left),
            "upper": None if np.isinf(interval.right) else float(interval.right),
            "orders": int(row["count"]),
            "order_share_pct": share(row["count"], total_orders),
            "revenue": float(row["sum"]),
            "revenue_share_pct": share(row["sum"], total_revenue),
        }
        for interval, row in grouped.iterrows()
    ]
    return payload | {
        "mean_order_value": float(order_values.mean()),
        "median_order_value": float(order_values.median()),
        "buckets": buckets,
    }
