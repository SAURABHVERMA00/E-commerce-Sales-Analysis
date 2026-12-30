"""Charts for the e-commerce sales analysis (Matplotlib + Seaborn).

Every public function draws ONE figure, saves it as a PNG in the
visualizations/ folder and returns the Figure so a notebook can display it.

House style, applied to every chart:
    - one colour per data series; a second colour only for a second series
    - a plain-English title that states what the chart shows
    - rupees formatted the Indian way, in lakh (L) and crore (Cr)
    - light horizontal or vertical gridlines only, no chart borders
    - never two different y-scales on one plot
"""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter, PercentFormatter

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[1] / "visualizations"

# Colours
PRIMARY = "#257de0"        # main series (blue)
SECONDARY = "#f47230"      # second series (orange)
MUTED = "#c2c2c2"          # context / de-emphasised marks
INK = "#191919"            # titles and data labels
INK_SOFT = "#666666"       # axis labels, subtitles, notes
GRID = "#e7e7e7"
SEQUENTIAL_BLUES = LinearSegmentedColormap.from_list(
    "sequential_blues", ["#eef5fe", "#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"]
)


# --------------------------------------------------------------------------
# Style and small helpers
# --------------------------------------------------------------------------
def set_style():
    """Apply the shared look to every chart created afterwards."""
    sns.set_theme(
        style="whitegrid",
        rc={
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": MUTED,
            "axes.labelcolor": INK_SOFT,
            "axes.labelsize": 11,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": INK_SOFT,
            "ytick.color": INK_SOFT,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "text.color": INK,
            "legend.frameon": False,
            "font.family": "sans-serif",
        },
    )


def format_inr(value, _position=None):
    """70283067 -> '₹7.03 Cr', 856000 -> '₹8.6 L', 45600 -> '₹46K', 320 -> '₹320'.

    One crore is 1,00,00,000 (ten million) and one lakh is 1,00,000.
    """
    magnitude = abs(value)
    if magnitude >= 1e7:
        return f"₹{value / 1e7:.2f} Cr"
    if magnitude >= 1e5:
        return f"₹{value / 1e5:.1f} L"
    if magnitude >= 1e3:
        return f"₹{value / 1e3:.0f}K"
    return f"₹{value:.0f}"


def format_count(value, _position=None):
    """12345 -> '12.3K', 950 -> '950'."""
    if abs(value) >= 1_000:
        return f"{value / 1_000:.1f}K".replace(".0K", "K")
    return f"{value:.0f}"


INR_FORMATTER = FuncFormatter(format_inr)
COUNT_FORMATTER = FuncFormatter(format_count)


def add_titles(ax, title, subtitle=None):
    """Bold left-aligned title with an optional explanatory subtitle."""
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=INK, pad=28 if subtitle else 12)
    if subtitle:
        ax.text(0, 1.03, subtitle, transform=ax.transAxes, fontsize=10, color=INK_SOFT, va="bottom")


def save_figure(fig, filename, output_dir=DEFAULT_OUTPUT_DIR):
    """Save a figure as a PNG and return the path it was written to."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / filename
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    return path


def shorten(text, max_length=38):
    """Trim long names so axis labels stay readable."""
    text = str(text).strip()
    return text if len(text) <= max_length else text[: max_length - 1].rstrip() + "…"


def _horizontal_bars(ax, labels, values, value_formatter, color=PRIMARY):
    """Ranked horizontal bars with the value written at the end of each bar.

    Horizontal bars are used for rankings because long category names
    (product names, states) can be read without rotating the text.
    """
    labels = list(labels)
    values = list(values)
    sns.barplot(x=values, y=labels, color=color, orient="h", ax=ax, width=0.62, saturation=1)
    largest = max(values)
    for position, value in enumerate(values):
        ax.text(value + largest * 0.012, position, value_formatter(value), va="center", fontsize=10, color=INK)
    ax.set_xlim(0, largest * 1.14)
    ax.grid(axis="y", visible=False)
    ax.set_ylabel("")
    ax.tick_params(axis="y", length=0)


def format_pct(value, _position=None):
    return f"{value:.1f}%"


def _columns(ax, labels, values, value_formatter, color=PRIMARY, label_values=True):
    """Vertical bars for a short, ordered set of categories (months, sizes, weekdays)."""
    labels = [str(label) for label in labels]
    values = list(values)
    ax.bar(labels, values, color=color, width=0.62)
    if label_values:
        for position, value in enumerate(values):
            ax.text(position, value, value_formatter(value), ha="center", va="bottom", fontsize=10, color=INK)
    ax.grid(axis="x", visible=False)
    ax.margins(y=0.12)


# --------------------------------------------------------------------------
# Products
# --------------------------------------------------------------------------
def plot_top_products_by_quantity(products, top=10, output_dir=DEFAULT_OUTPUT_DIR):
    top_products = products.nlargest(top, "NetUnits")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    _horizontal_bars(ax, top_products["Product"].map(shorten), top_products["NetUnits"], format_count)
    ax.xaxis.set_major_formatter(COUNT_FORMATTER)
    ax.set_xlabel("Net units sold (units sold minus units returned)")
    add_titles(ax, f"Top {top} products by quantity sold", "A product is a style code; its sizes are combined")
    save_figure(fig, "01_top10_products_by_quantity.png", output_dir)
    return fig


def plot_top_products_by_revenue(products, top=10, output_dir=DEFAULT_OUTPUT_DIR):
    top_products = products.nlargest(top, "NetRevenue")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    _horizontal_bars(ax, top_products["Product"].map(shorten), top_products["NetRevenue"], format_inr)
    ax.xaxis.set_major_formatter(INR_FORMATTER)
    ax.set_xlabel("Net revenue (gross sales minus returned orders)")
    add_titles(ax, f"Top {top} products by revenue", "A product is a style code; its sizes are combined")
    save_figure(fig, "02_top10_products_by_revenue.png", output_dir)
    return fig


def plot_category_revenue(categories, output_dir=DEFAULT_OUTPUT_DIR):
    fig, ax = plt.subplots(figsize=(10, 5))
    _horizontal_bars(ax, categories["Category"], categories["NetRevenue"], format_inr)
    ax.xaxis.set_major_formatter(INR_FORMATTER)
    ax.set_xlabel("Net revenue")
    top = categories.iloc[0]
    add_titles(ax, "Revenue by product category", f"{top['Category']} generates {top['NetRevenuePct']:.1f}% of net revenue")
    save_figure(fig, "03_revenue_by_category.png", output_dir)
    return fig


def plot_size_distribution(sizes, output_dir=DEFAULT_OUTPUT_DIR):
    fig, ax = plt.subplots(figsize=(10, 5))
    _columns(ax, sizes["Size"], sizes["UnitsPct"], format_pct)
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.set_ylabel("Share of units sold")
    add_titles(ax, "Units sold by garment size", "Sizes in order from smallest to largest")
    save_figure(fig, "04_units_by_size.png", output_dir)
    return fig


def plot_product_pareto(products, headlines, output_dir=DEFAULT_OUTPUT_DIR):
    """Cumulative share of revenue as products are added, best seller first."""
    product_pct = np.arange(1, len(products) + 1) / len(products) * 100
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(product_pct, products["CumulativeRevenuePct"], color=PRIMARY, linewidth=2)
    ax.fill_between(product_pct, products["CumulativeRevenuePct"], color=PRIMARY, alpha=0.08)
    ax.axvline(20, color=MUTED, linewidth=1)
    ax.annotate(
        f"Top 20% of products\n= {headlines['top_revenue_pct']:.1f}% of revenue",
        xy=(20, headlines["top_revenue_pct"]), xytext=(30, headlines["top_revenue_pct"] - 22),
        fontsize=10, color=INK, arrowprops={"arrowstyle": "-", "color": INK_SOFT},
    )
    ax.xaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 101)
    ax.set_xlabel("Share of products, ranked by net revenue")
    ax.set_ylabel("Cumulative share of net revenue")
    add_titles(ax, "Revenue concentration across products (Pareto curve)",
               f"{headlines['count_for_target']:,} of {headlines['items']:,} products generate 80% of net revenue")
    save_figure(fig, "05_pareto_product_revenue.png", output_dir)
    return fig


# --------------------------------------------------------------------------
# Time
# --------------------------------------------------------------------------
def plot_daily_revenue(daily, output_dir=DEFAULT_OUTPUT_DIR):
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(daily["Date"], daily["NetRevenue"], color=MUTED, linewidth=1, label="Daily net revenue")
    ax.plot(daily["Date"], daily["NetRevenue7DayAvg"], color=PRIMARY, linewidth=2, label="7-day average")
    ax.yaxis.set_major_formatter(INR_FORMATTER)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_ylim(bottom=0)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left", ncols=2)
    add_titles(ax, "Daily net revenue", "The 7-day average smooths out the day-to-day noise")
    save_figure(fig, "06_daily_revenue_trend.png", output_dir)
    return fig


def _month_colors(monthly, partial_days):
    """Faded bars for months with too few trading days to compare fairly."""
    return [MUTED if days < partial_days else PRIMARY for days in monthly["TradingDays"]]


def plot_monthly_revenue(monthly, partial_days=15, output_dir=DEFAULT_OUTPUT_DIR):
    labels = monthly["YearMonth"].dt.strftime("%b %Y")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, monthly["NetRevenue"], color=_month_colors(monthly, partial_days), width=0.62)
    for position, value in enumerate(monthly["NetRevenue"]):
        ax.text(position, value, format_inr(value), ha="center", va="bottom", fontsize=10, color=INK)
    ax.yaxis.set_major_formatter(INR_FORMATTER)
    ax.grid(axis="x", visible=False)
    ax.margins(y=0.12)
    add_titles(ax, "Monthly net revenue", f"Grey bars are months with fewer than {partial_days} trading days in the data")
    save_figure(fig, "07_monthly_revenue.png", output_dir)
    return fig


def plot_monthly_orders(monthly, partial_days=15, output_dir=DEFAULT_OUTPUT_DIR):
    labels = monthly["YearMonth"].dt.strftime("%b %Y")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, monthly["Orders"], color=_month_colors(monthly, partial_days), width=0.62)
    for position, value in enumerate(monthly["Orders"]):
        ax.text(position, value, f"{value:,}", ha="center", va="bottom", fontsize=10, color=INK)
    ax.yaxis.set_major_formatter(COUNT_FORMATTER)
    ax.grid(axis="x", visible=False)
    ax.margins(y=0.12)
    add_titles(ax, "Monthly number of orders", f"Grey bars are months with fewer than {partial_days} trading days in the data")
    save_figure(fig, "08_monthly_orders.png", output_dir)
    return fig


def plot_weekday_revenue(by_day_of_week, output_dir=DEFAULT_OUTPUT_DIR):
    fig, ax = plt.subplots(figsize=(10, 5))
    _columns(ax, by_day_of_week["DayOfWeek"], by_day_of_week["RevenuePerTradingDay"], format_inr)
    ax.yaxis.set_major_formatter(INR_FORMATTER)
    ax.set_ylabel("Average gross revenue per day")
    add_titles(ax, "Revenue by day of the week", "Average per trading day, so days that occur more often are not favoured")
    save_figure(fig, "09_revenue_by_weekday.png", output_dir)
    return fig


def plot_order_value_distribution(orders, output_dir=DEFAULT_OUTPUT_DIR):
    values = orders["OrderValue"]
    upper = values.quantile(0.99)
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.histplot(values[values <= upper], bins=40, color=PRIMARY, edgecolor="white", alpha=1, ax=ax)
    for value, label, offset in [(values.median(), "Median", -1), (values.mean(), "Mean", 1)]:
        ax.axvline(value, color=INK, linewidth=1, linestyle="--")
        ax.text(value, ax.get_ylim()[1] * 0.96, f" {label} {format_inr(value)} " , ha="left" if offset > 0 else "right",
                va="top", fontsize=10, color=INK)
    # Whole rupees here: the lakh/crore formatter would round ₹1,250 and ₹1,500 to the same label.
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _position: f"₹{value:,.0f}"))
    ax.yaxis.set_major_formatter(COUNT_FORMATTER)
    ax.set_xlabel("Order value")
    ax.set_ylabel("Number of orders")
    ax.grid(axis="x", visible=False)
    add_titles(ax, "Distribution of order value", f"Orders up to the 99th percentile (₹{upper:,.0f}); larger orders are not shown")
    save_figure(fig, "10_order_value_distribution.png", output_dir)
    return fig


# --------------------------------------------------------------------------
# Geography
# --------------------------------------------------------------------------
def plot_state_revenue(states, top=12, output_dir=DEFAULT_OUTPUT_DIR):
    top_states = states[states["State"] != "Unknown"].head(top)
    fig, ax = plt.subplots(figsize=(10, 6))
    _horizontal_bars(ax, top_states["State"], top_states["NetRevenue"], format_inr)
    ax.xaxis.set_major_formatter(INR_FORMATTER)
    ax.set_xlabel("Net revenue")
    add_titles(ax, f"Top {top} states by revenue", f"Together {top_states['NetRevenuePct'].sum():.1f}% of net revenue")
    save_figure(fig, "11_state_revenue.png", output_dir)
    return fig


# --------------------------------------------------------------------------
# Orders and fulfilment
# --------------------------------------------------------------------------
def plot_order_status(statuses, output_dir=DEFAULT_OUTPUT_DIR):
    fig, ax = plt.subplots(figsize=(10, 4.8))
    _horizontal_bars(ax, statuses["StatusGroup"], statuses["Lines"], lambda value: f"{value:,.0f}")
    ax.xaxis.set_major_formatter(COUNT_FORMATTER)
    ax.set_xlabel("Order lines")
    add_titles(ax, "What happened to each order line", "'Shipped' is Amazon-fulfilled: the file does not say whether those parcels were delivered or returned")
    save_figure(fig, "12_order_status.png", output_dir)
    return fig


def plot_cancellation_by_category(rates, min_lines=200, output_dir=DEFAULT_OUTPUT_DIR):
    large = rates[rates["LinesPlaced"] >= min_lines].sort_values("CancellationRatePct", ascending=False)
    fig, ax = plt.subplots(figsize=(10, 5))
    _columns(ax, large.index, large["CancellationRatePct"], format_pct)
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.set_ylabel("Share of order lines cancelled")
    add_titles(ax, "Cancellation rate by category", f"Categories with at least {min_lines} order lines")
    save_figure(fig, "13_cancellation_rate_by_category.png", output_dir)
    return fig


def plot_fulfilment_comparison(channels, output_dir=DEFAULT_OUTPUT_DIR):
    """Two small charts side by side, each with its own single y-axis."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.8))
    _columns(left, channels["Fulfilment"], channels["RevenuePct"], format_pct)
    left.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    left.set_title("Share of gross revenue", loc="left", fontsize=11, color=INK_SOFT)
    _columns(right, channels["Fulfilment"], channels["CancellationRatePct"], format_pct)
    right.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    right.set_title("Cancellation rate (order lines)", loc="left", fontsize=11, color=INK_SOFT)
    fig.suptitle("Amazon fulfilment versus merchant fulfilment", x=0.06, ha="left", fontsize=14, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save_figure(fig, "14_fulfilment_comparison.png", output_dir)
    return fig


def plot_daily_cancellation_rate(daily_cancellations, output_dir=DEFAULT_OUTPUT_DIR):
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.plot(daily_cancellations["Date"], daily_cancellations["CancellationRatePct"], color=MUTED, linewidth=1, label="Daily rate")
    ax.plot(daily_cancellations["Date"], daily_cancellations["CancellationRate7DayPct"], color=PRIMARY, linewidth=2, label="7-day rate")
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_ylim(bottom=0)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left", ncols=2)
    add_titles(ax, "Cancellation rate over time", "Share of order lines cancelled, by order date")
    save_figure(fig, "15_cancellation_rate_over_time.png", output_dir)
    return fig
