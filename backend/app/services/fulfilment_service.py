"""Order outcomes: statuses, cancellations, returns, and how they differ by
channel, customer type, category and region."""

import numpy as np
import pandas as pd

from app.services.analytics_service import filters_payload
from app.services.data_store import AnalyticsView, sales_analysis
from app.services.serialization import number, share, to_records

SEGMENT_COLUMNS = {
    "Segment": "segment", "GrossRevenue": "gross_revenue", "RevenuePct": "revenue_share_pct", "Orders": "orders",
    "AvgOrderValue": "average_order_value", "LinesPlaced": "lines_placed", "CancelledLines": "cancelled_lines",
    "CancellationRatePct": "cancellation_rate_pct", "ReturnValue": "returns_value", "ReturnRatePct": "return_rate_pct",
}
RATE_COLUMNS = {
    "Name": "name", "LinesPlaced": "lines_placed", "CancelledLines": "cancelled_lines",
    "CancellationRatePct": "cancellation_rate_pct",
}
STATUS_COLUMNS = {"StatusGroup": "status", "Lines": "lines", "LinesPct": "lines_share_pct", "Value": "value"}


def has_lines(view: AnalyticsView) -> bool:
    """True when the selection has any order line, billed or cancelled."""
    return not (view.sales.empty and view.cancelled.empty)


def channel_frame(view: AnalyticsView) -> pd.DataFrame:
    """One row per channel. The return rate is blank for channels whose
    returns the file does not record (see sales_analysis)."""
    channels = view.channels.rename(columns={"Fulfilment": "Segment"}).copy()
    channels.loc[channels["Segment"].isin(view.silent_channels), "ReturnRatePct"] = np.nan
    return channels


def customer_type_frame(view: AnalyticsView) -> pd.DataFrame:
    table = sales_analysis.segment_summary(view.sales, view.returns, view.cancelled, "CustomerType")
    table = table.rename(columns={"CustomerType": "Segment"})
    if view.silent_channels:
        # Part of each group's revenue can never show a return, so a blended rate would mislead.
        table["ReturnRatePct"] = np.nan
    return table


def fulfilment_summary(view: AnalyticsView) -> dict:
    payload = {"filters": filters_payload(view)}
    if not has_lines(view):
        return payload | {"kpis": None, "statuses": [], "channels": [], "customer_types": []}

    statuses = sales_analysis.status_summary(view.sales, view.cancelled)
    lines_placed = len(view.sales) + len(view.cancelled)
    recorded_sales = view.sales[~view.sales["Fulfilment"].isin(view.silent_channels)]
    kpis = {
        "lines_placed": lines_placed,
        "billed_lines": len(view.sales),
        "cancelled_lines": len(view.cancelled),
        "cancellation_rate_pct": share(len(view.cancelled), lines_placed),
        "cancelled_value_recorded": number(view.cancelled["Revenue"].sum()),
        "cancelled_lines_with_value": int(view.cancelled["Revenue"].notna().sum()),
        "returned_lines": len(view.returns),
        "returns_value": number(view.returns["Revenue"].sum()),
        "recorded_billed_lines": len(recorded_sales),
        "recorded_return_rate_pct": sales_analysis.recorded_return_rate(view.sales, view.returns, view.silent_channels),
    }
    payload |= {"kpis": kpis, "statuses": to_records(statuses, STATUS_COLUMNS)}
    if view.sales.empty:
        return payload | {"channels": [], "customer_types": []}
    return payload | {
        "channels": to_records(channel_frame(view), SEGMENT_COLUMNS),
        "customer_types": to_records(customer_type_frame(view), SEGMENT_COLUMNS),
    }


def _rates(view: AnalyticsView, by: str) -> pd.DataFrame:
    table = sales_analysis.cancellation_rate(view.sales, view.cancelled, by)
    table.index.name = "Name"
    return table.sort_values("LinesPlaced", ascending=False).reset_index()


def cancellations(view: AnalyticsView) -> dict:
    payload = {"filters": filters_payload(view)}
    if not has_lines(view):
        return payload | {"daily": [], "by_category": [], "by_region": [], "returns_by_category": []}

    daily = sales_analysis.daily_cancellations(view.sales, view.cancelled)
    returns_by_category = sales_analysis.returns_by(view.sales, view.returns, "Category", view.silent_channels)
    returns_by_category = returns_by_category[returns_by_category["GrossRevenue"] > 0]
    return payload | {
        "daily": to_records(daily, {
            "Date": "date", "LinesPlaced": "lines_placed", "CancelledLines": "cancelled_lines",
            "CancellationRatePct": "cancellation_rate_pct", "CancellationRate7DayPct": "cancellation_rate_7d_pct",
        }),
        "by_category": to_records(_rates(view, "Category"), RATE_COLUMNS),
        "by_region": to_records(_rates(view, "State"), RATE_COLUMNS),
        "returns_by_category": to_records(returns_by_category, {
            "Category": "name", "GrossRevenue": "gross_revenue", "UnitsSold": "units_sold",
            "ReturnValue": "returns_value", "ReturnRatePct": "return_rate_pct",
        }),
    }
