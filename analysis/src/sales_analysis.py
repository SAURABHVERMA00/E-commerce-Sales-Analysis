"""Analysis functions. Each takes cleaned DataFrames and returns a summary table.

Vocabulary used throughout:
    GrossRevenue  value of every line that was shipped or is in progress
    ReturnValue   value of shipped lines that came back (negative)
    NetRevenue    GrossRevenue + ReturnValue

Some files record returns for only part of the business. In the bundled Amazon
report, orders fulfilled by Amazon stop at "Shipped" and never say whether the
parcel came back. Such channels are found from the data (see
`channels_without_return_data`) and left out of return rates.
"""

import numpy as np
import pandas as pd

from src.data_cleaning import SIZE_ORDER, STATUS_GROUP_ORDER
from src.dataset_profile import BUSINESS

MIN_EXPECTED_RETURNS = 10


def revenue_with_returns(sales, returns, by):
    """Gross revenue, returns and net revenue for each value of `by`.

    The two tables are grouped separately and then joined, because a group
    can have sales but no returns (the missing side becomes 0).
    """
    gross = sales.groupby(by, observed=True).agg(GrossRevenue=("Revenue", "sum"), UnitsSold=("Quantity", "sum"))
    back = returns.groupby(by, observed=True).agg(ReturnValue=("Revenue", "sum"), UnitsReturned=("Quantity", "sum"))
    table = gross.join(back, how="left").fillna({"ReturnValue": 0.0, "UnitsReturned": 0})
    table["UnitsReturned"] = table["UnitsReturned"].astype(int)
    table["NetRevenue"] = table["GrossRevenue"] + table["ReturnValue"]
    table["NetUnits"] = table["UnitsSold"] + table["UnitsReturned"]
    return table


def _pct(part, total):
    return part / total * 100 if total else 0.0


def cancellation_rate(sales, cancelled, by=None):
    """Share of order lines that were cancelled before shipping.

    Lines placed = billed lines + cancelled lines. The rate is counted in
    lines, not rupees, because most cancelled lines have no amount recorded.
    """
    if by is None:
        placed = len(sales) + len(cancelled)
        return _pct(len(cancelled), placed)
    billed = sales.groupby(by, observed=True).size().rename("BilledLines")
    lost = cancelled.groupby(by, observed=True).size().rename("CancelledLines")
    table = pd.concat([billed, lost], axis=1).fillna(0).astype(int)
    table["LinesPlaced"] = table["BilledLines"] + table["CancelledLines"]
    table["CancellationRatePct"] = table["CancelledLines"] / table["LinesPlaced"] * 100
    return table


def channels_without_return_data(sales, returns, min_expected=MIN_EXPECTED_RETURNS):
    """Channels whose returns the file evidently does not record.

    A channel is listed when it has no returned line at all although, at the
    return rate of the other channels, at least `min_expected` were to be
    expected. Ten expected and none seen does not happen by chance, so the
    data is missing; a small channel with no returns is simply left alone.
    """
    billed = sales.groupby("Fulfilment").size()
    returned = returns.groupby("Fulfilment").size().reindex(billed.index, fill_value=0)
    recording = returned > 0
    if not recording.any():
        return []
    rate = returned[recording].sum() / billed[recording].sum()
    return sorted(billed.index[~recording & (billed * rate >= min_expected)])


def recorded_return_rate(sales, returns, silent_channels=()):
    """Returned value as a share of gross revenue, on channels that record returns."""
    recorded_gross = sales.loc[~sales["Fulfilment"].isin(list(silent_channels)), "Revenue"].sum()
    return _pct(-returns["Revenue"].sum(), recorded_gross)


def overall_kpis(sales, returns, cancelled, orders, silent_channels=None):
    """Headline numbers for the whole selection, as a one-column table.

    `silent_channels` are the channels without return data. Leave it out to
    have them worked out from the rows given.
    """
    if silent_channels is None:
        silent_channels = channels_without_return_data(sales, returns)
    gross = sales["Revenue"].sum()
    returned = returns["Revenue"].sum()
    metrics = {
        "Gross revenue": gross,
        "Returns value": returned,
        "Net revenue": gross + returned,
        "Return rate (% of gross revenue)": _pct(-returned, gross),
        "Return rate where returns are recorded (%)": recorded_return_rate(sales, returns, silent_channels),
        "Total orders": sales["OrderID"].nunique(),
        "Order lines billed": len(sales),
        "Units sold": sales["Quantity"].sum(),
        "Net units after returns": sales["Quantity"].sum() + returns["Quantity"].sum(),
        "Products sold": sales["Style"].nunique(),
        "SKUs sold": sales["SKU"].nunique(),
        "Categories": sales["Category"].nunique(),
        "Regions": sales.loc[sales["State"] != "Unknown", "State"].nunique(),
        "Average order value (mean)": orders["OrderValue"].mean(),
        "Median order value": orders["OrderValue"].median(),
        "Average units per order": orders["Items"].mean(),
        "Average selling price per unit": gross / sales["Quantity"].sum() if sales["Quantity"].sum() else np.nan,
        "Cancelled order lines": len(cancelled),
        "Cancellation rate (% of order lines)": cancellation_rate(sales, cancelled),
        "Share of gross revenue from business buyers (%)": _pct(
            sales.loc[sales["CustomerType"] == BUSINESS, "Revenue"].sum(), gross
        ),
        "Share of gross revenue without return data (%)": _pct(
            sales.loc[sales["Fulfilment"].isin(list(silent_channels)), "Revenue"].sum(), gross
        ),
    }
    return pd.DataFrame({"value": metrics})


# --------------------------------------------------------------------------
# Products
# --------------------------------------------------------------------------
def product_summary(sales, returns):
    """One row per product, ranked by net revenue."""
    table = revenue_with_returns(sales, returns, "Style")
    details = sales.groupby("Style").agg(
        Product=("Product", "first"),
        Category=("Category", "first"),
        Orders=("OrderID", "nunique"),
        Sizes=("Size", "nunique"),
        States=("State", "nunique"),
    )
    table = details.join(table)
    table["AvgUnitPrice"] = table["GrossRevenue"] / table["UnitsSold"]
    table = table.sort_values("NetRevenue", ascending=False).reset_index()
    table["NetRevenuePct"] = table["NetRevenue"] / table["NetRevenue"].sum() * 100
    table["CumulativeRevenuePct"] = table["NetRevenuePct"].cumsum()
    table["Rank"] = np.arange(1, len(table) + 1)
    return table


def category_summary(sales, returns, cancelled):
    """Revenue, order value and cancellation rate for each product category."""
    table = revenue_with_returns(sales, returns, "Category")
    details = sales.groupby("Category").agg(Orders=("OrderID", "nunique"), Products=("Style", "nunique"))
    rates = cancellation_rate(sales, cancelled, "Category")
    table = table.join(details).join(rates[["CancelledLines", "CancellationRatePct"]], how="left")
    table["AvgUnitPrice"] = table["GrossRevenue"] / table["UnitsSold"]
    table["NetRevenuePct"] = table["NetRevenue"] / table["NetRevenue"].sum() * 100
    return table.sort_values("NetRevenue", ascending=False).reset_index()


def size_summary(sales, returns):
    """Units and revenue by variant.

    Clothing sizes are shown in size order (XS ... 6XL, Free); any other
    kind of variant (colours, pack sizes) is ordered by units sold.
    """
    table = revenue_with_returns(sales, returns, "Size")
    table["UnitsPct"] = table["UnitsSold"] / table["UnitsSold"].sum() * 100
    table["NetRevenuePct"] = table["NetRevenue"] / table["NetRevenue"].sum() * 100
    known = [size for size in SIZE_ORDER if size in table.index]
    if not known:
        return table.sort_values("UnitsSold", ascending=False).reset_index()
    return table.loc[known + sorted(set(table.index) - set(SIZE_ORDER))].reset_index()


def pareto_headlines(products, top_share=20, revenue_target=80):
    """Two ways to state revenue concentration across products."""
    count = len(products)
    top_count = max(int(np.ceil(count * top_share / 100)), 1)
    reached = int((products["CumulativeRevenuePct"] < revenue_target).sum()) + 1
    return {
        "items": count,
        "top_count": top_count,
        "top_revenue_pct": float(products["NetRevenuePct"].head(top_count).sum()),
        "count_for_target": min(reached, count),
        "pct_for_target": min(reached, count) / count * 100,
    }


# --------------------------------------------------------------------------
# Time
# --------------------------------------------------------------------------
def monthly_summary(sales, returns, cancelled, orders):
    """Revenue, orders and order value for each calendar month."""
    table = revenue_with_returns(sales, returns, "YearMonth")
    by_order = orders.groupby("YearMonth").agg(
        Orders=("OrderID", "size"), AvgOrderValue=("OrderValue", "mean"), MedianOrderValue=("OrderValue", "median")
    )
    days = sales.groupby("YearMonth")["Date"].nunique().rename("TradingDays")
    rates = cancellation_rate(sales, cancelled, "YearMonth")["CancellationRatePct"]
    table = table.join(by_order).join(days).join(rates, how="left")
    table["RevenuePerDay"] = table["NetRevenue"] / table["TradingDays"]
    table["NetRevenueGrowthPct"] = table["NetRevenue"].pct_change() * 100
    return table.reset_index()


def daily_summary(sales, returns, window=7):
    """Revenue and orders for each day, with a moving average to smooth noise."""
    table = revenue_with_returns(sales, returns, "Date")
    table["Orders"] = sales.groupby("Date")["OrderID"].nunique()
    table["NetRevenue7DayAvg"] = table["NetRevenue"].rolling(window, min_periods=1).mean()
    return table.reset_index()


def day_of_week_summary(sales):
    """Average trading day for each day of the week.

    Totals alone would mislead when the period contains more Mondays than
    Sundays, so revenue is divided by the number of such days in the data.
    """
    table = sales.groupby("DayOfWeek", observed=True).agg(
        GrossRevenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), TradingDays=("Date", "nunique")
    )
    table["RevenuePerTradingDay"] = table["GrossRevenue"] / table["TradingDays"]
    table["OrdersPerTradingDay"] = table["Orders"] / table["TradingDays"]
    table["AvgOrderValue"] = table["GrossRevenue"] / table["Orders"]
    return table.reset_index()


def weekday_weekend_summary(sales):
    """Compare weekdays (Mon-Fri) with weekends (Sat-Sun) per trading day."""
    labelled = sales.assign(DayType=np.where(sales["IsWeekend"], "Weekend", "Weekday"))
    table = labelled.groupby("DayType").agg(
        GrossRevenue=("Revenue", "sum"), Orders=("OrderID", "nunique"), TradingDays=("Date", "nunique")
    )
    table["RevenuePct"] = table["GrossRevenue"] / table["GrossRevenue"].sum() * 100
    table["RevenuePerTradingDay"] = table["GrossRevenue"] / table["TradingDays"]
    table["OrdersPerTradingDay"] = table["Orders"] / table["TradingDays"]
    table["AvgOrderValue"] = table["GrossRevenue"] / table["Orders"]
    return table.reset_index()


# --------------------------------------------------------------------------
# Geography
# --------------------------------------------------------------------------
def state_summary(sales, returns, cancelled):
    """Revenue, orders and cancellation rate for each region (state, country, ...)."""
    table = revenue_with_returns(sales, returns, "State")
    details = sales.groupby("State").agg(Orders=("OrderID", "nunique"), Cities=("City", "nunique"))
    rates = cancellation_rate(sales, cancelled, "State")
    table = table.join(details).join(rates[["CancelledLines", "CancellationRatePct"]], how="left")
    table["AvgOrderValue"] = table["GrossRevenue"] / table["Orders"]
    table["NetRevenuePct"] = table["NetRevenue"] / table["NetRevenue"].sum() * 100
    return table.sort_values("NetRevenue", ascending=False).reset_index()


def city_summary(sales, returns, top=15):
    """The cities with the highest net revenue."""
    table = revenue_with_returns(sales, returns, ["City", "State"])
    table["Orders"] = sales.groupby(["City", "State"])["OrderID"].nunique()
    table["NetRevenuePct"] = table["NetRevenue"] / table["NetRevenue"].sum() * 100
    table = table.reset_index()
    table = table[table["City"] != "Unknown"]
    return table.sort_values("NetRevenue", ascending=False).head(top).reset_index(drop=True)


# --------------------------------------------------------------------------
# Orders and fulfilment
# --------------------------------------------------------------------------
def status_summary(sales, cancelled):
    """How many order lines ended in each status group, and their value."""
    lines = pd.concat([sales, cancelled])
    table = lines.groupby("StatusGroup").agg(Lines=("OrderID", "size"), Value=("Revenue", "sum"))
    order = [group for group in STATUS_GROUP_ORDER if group in table.index]
    table = table.loc[order]
    table["LinesPct"] = table["Lines"] / table["Lines"].sum() * 100
    return table.reset_index()


def segment_summary(sales, returns, cancelled, by):
    """Compare groups of orders, e.g. by fulfilment channel or customer type."""
    table = revenue_with_returns(sales, returns, by)
    table["Orders"] = sales.groupby(by)["OrderID"].nunique()
    rates = cancellation_rate(sales, cancelled, by)
    table = table.join(rates[["LinesPlaced", "CancelledLines", "CancellationRatePct"]], how="outer").fillna(0)
    table["AvgOrderValue"] = table["GrossRevenue"] / table["Orders"]
    table["RevenuePct"] = table["GrossRevenue"] / table["GrossRevenue"].sum() * 100
    table["ReturnRatePct"] = table["ReturnValue"].abs() / table["GrossRevenue"] * 100
    return table.sort_values("GrossRevenue", ascending=False).reset_index()


def daily_cancellations(sales, cancelled, window=7):
    """Cancellation rate for each day, with a moving average."""
    table = cancellation_rate(sales, cancelled, "Date").sort_index()
    smoothed = table[["CancelledLines", "LinesPlaced"]].rolling(window, min_periods=1).sum()
    table["CancellationRate7DayPct"] = smoothed["CancelledLines"] / smoothed["LinesPlaced"] * 100
    return table.reset_index()


def returns_by(sales, returns, by, silent_channels=()):
    """Return rate split by `by`, on channels that record returns.

    Channels without return data are left out of both sides, because a
    return rate over revenue that can never show a return would be too low.
    """
    recorded = sales[~sales["Fulfilment"].isin(list(silent_channels))]
    table = revenue_with_returns(recorded, returns, by)
    table["ReturnRatePct"] = table["ReturnValue"].abs() / table["GrossRevenue"] * 100
    return table.sort_values("GrossRevenue", ascending=False).reset_index()
