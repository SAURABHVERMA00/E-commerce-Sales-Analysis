"""Data-driven insights and rule-based recommendations.

Nothing here is generated text from a language model. Every insight is a
template filled with numbers calculated from the current view, and every
recommendation is emitted only when its rule is met; the numbers that
triggered it are returned as `evidence`.

The sentences are written here in English. `say(...)` returns them in the
requested language; the Hindi wording lives in insight_text.py. `category`
and `priority` stay in English in the API response because the dashboard
uses them as keys and translates them itself.
"""

from datetime import datetime, timezone

from app.services import analytics_service, fulfilment_service
from app.services.data_store import AnalyticsView, sales_analysis
from app.services.insight_text import Wording
from app.services.money import money
from src.dataset_profile import BUSINESS, CONSUMER

# Thresholds for the recommendation rules, in one place so they are easy to review.
MIN_LINES = 500                     # order lines needed before a rate is trusted
CANCELLATION_RATE = 10.0
CHANNEL_GAP_POINTS = 3.0            # percentage points between two cancellation rates
RETURN_RATE = 5.0
MIN_PRODUCTS = 50
PRODUCT_CONCENTRATION_SHARE = 60.0  # top-20% share that counts as "concentrated"
CATEGORY_DEPENDENCE_SHARE = 40.0
TOP_VARIANTS = 3
TOP_VARIANT_SHARE = 45.0
MIN_REGIONS = 10
TOP_REGIONS = 5
TOP_REGION_SHARE = 50.0
REGION_GAP_POINTS = 3.0
SINGLE_ITEM_UNITS = 1.2             # average units per order below which orders are "single item"
MIN_B2B_ORDERS = 100
B2B_SHARE = 2.0
B2B_ORDER_VALUE_UPLIFT = 1.05
DECLINE_MIN_MONTHS = 3


def pct(value: float) -> str:
    return f"{value:.1f}%"


def names(values) -> str:
    return ", ".join(str(value) for value in values)


def _insight(identifier: str, category: str, title: str, value: str, description: str) -> dict:
    return {"id": identifier, "category": category, "title": title, "value": value, "description": description}


def _recommendation(identifier: str, priority: str, title: str, rationale: str, evidence: list[str]) -> dict:
    return {"id": identifier, "priority": priority, "title": title, "rationale": rationale, "evidence": evidence}


def build_insights(view: AnalyticsView, lang: str = "en") -> dict:
    payload = {
        "filters": analytics_service.filters_payload(view),
        "generated_at": datetime.now(timezone.utc),
        "insights": [],
        "recommendations": [],
    }
    if view.is_empty:
        return payload

    profile = view.profile
    can = profile.capabilities
    region_label, channel_label, variant_label = profile.label("region"), profile.label("channel"), profile.label("variant")
    silent = list(view.silent_channels)

    say = Wording(lang)

    def cash(value: float) -> str:
        return money(value, profile, say.lang)

    insights: list[dict] = []
    recommendations: list[dict] = []
    overview = analytics_service.overview(view)
    monthly = analytics_service.monthly_frame(view)
    complete = monthly.loc[~monthly["IsPartial"]]
    lines_placed = len(view.sales) + len(view.cancelled)
    has_returns = overview["returns_value"] < 0
    has_cancellations = overview["cancelled_lines"] > 0

    # ---------------------------------------------------------- revenue
    if has_returns:
        revenue_detail = say(
            "Gross sales of {gross} minus {returns} of returns, from {orders} orders.",
            gross=cash(overview["gross_revenue"]), returns=cash(-overview["returns_value"]),
            orders=f"{overview['total_orders']:,}",
        )
    else:
        revenue_detail = say(
            "From {orders} orders. The selection contains no returns.", orders=f"{overview['total_orders']:,}",
        )
    insights.append(_insight(
        "net-revenue", "Revenue", say("Net revenue"), cash(overview["total_revenue"]), revenue_detail,
    ))

    # Each variant is a whole sentence, because word order differs between the languages.
    median, units = cash(overview["median_order_value"]), f"{overview['avg_units_per_order']:.2f}"
    if not can["quantity"]:
        order_detail = say("The median order is {median}.", median=median)
    elif overview["avg_units_per_order"] < SINGLE_ITEM_UNITS:
        order_detail = say(
            "The median order is {median} and the average order contains {units} units, "
            "so most orders are a single item.", median=median, units=units,
        )
    else:
        order_detail = say(
            "The median order is {median} and the average order contains {units} units.", median=median, units=units,
        )
    insights.append(_insight(
        "order-value", "Revenue", say("Average order value"), cash(overview["average_order_value"]), order_detail,
    ))
    if len(complete) >= 2:
        best = complete.loc[complete["RevenuePerDay"].idxmax()]
        worst = complete.loc[complete["RevenuePerDay"].idxmin()]
        insights.append(_insight(
            "best-month", "Revenue", say("Strongest month per trading day"), say.month(best["Label"]),
            say(
                "{best} of net revenue per day, compared with {worst} in {month}. Per-day figures are used because "
                "the months have different numbers of days.",
                best=cash(best["RevenuePerDay"]), worst=cash(worst["RevenuePerDay"]), month=say.month(worst["Label"]),
            ),
        ))

    # ---------------------------------------------------------- products
    products = view.products
    categories = view.categories
    top_product = products.iloc[0]
    top_category = categories.iloc[0]
    headlines = sales_analysis.pareto_headlines(products)
    if can["product"]:
        insights.append(_insight(
            "top-product", "Products", say("Best-selling product"), top_product["Product"],
            say(
                "{revenue} of net revenue ({share} of the total) from {units} units.",
                revenue=cash(top_product["NetRevenue"]), share=pct(top_product["NetRevenuePct"]),
                units=f"{int(top_product['NetUnits']):,}",
            ),
        ))
    if can["category"]:
        insights.append(_insight(
            "top-category", "Products", say("Largest category"), say.word(top_category["Category"]),
            say(
                "{share} of net revenue, at an average price of {price} per unit.",
                share=pct(top_category["NetRevenuePct"]), price=cash(top_category["AvgUnitPrice"]),
            ),
        ))
    if can["product"] and len(products) >= MIN_PRODUCTS:
        insights.append(_insight(
            "product-concentration", "Products", say("Revenue from the top 20% of products"),
            pct(headlines["top_revenue_pct"]),
            say(
                "{top} of {total} products. {count} products ({share} of the range) generate 80% of net revenue.",
                top=f"{headlines['top_count']:,}", total=f"{headlines['items']:,}",
                count=f"{headlines['count_for_target']:,}", share=pct(headlines["pct_for_target"]),
            ),
        ))
    variants = sales_analysis.size_summary(view.sales, view.returns).sort_values("UnitsSold", ascending=False)
    top_variants = variants.head(TOP_VARIANTS)
    top_variant_share = top_variants["UnitsPct"].sum()
    if can["variant"]:
        insights.append(_insight(
            "variants", "Products", say("Best-selling {variants}", variants=say.plural(variant_label)),
            names(top_variants["Size"]),
            say("Together {share} of units sold.", share=pct(top_variant_share)),
        ))

    # ---------------------------------------------------------- geography
    regions = view.regions
    known_regions = regions[regions["State"] != "Unknown"]
    compare_regions = can["region"] and view.filters.region is None
    if compare_regions and len(known_regions) >= 2:
        top_region = known_regions.iloc[0]
        top_regions = known_regions.head(TOP_REGIONS)
        insights.append(_insight(
            "top-region", "Geography", say("Largest {region}", region=say.lower(region_label)), top_region["State"],
            say(
                "{share} of net revenue. The top {count} {regions} ({names}) generate {top_share}.",
                share=pct(top_region["NetRevenuePct"]), count=len(top_regions), regions=say.plural(region_label),
                names=names(top_regions["State"]), top_share=pct(top_regions["NetRevenuePct"].sum()),
            ),
        ))
    cities = sales_analysis.city_summary(view.sales, view.returns, top=1)
    if can["city"] and len(cities):
        city = cities.iloc[0]
        insights.append(_insight(
            "top-city", "Geography", say("Largest city"), city["City"],
            say(
                "{share} of net revenue from {orders} orders.",
                share=pct(city["NetRevenuePct"]), orders=f"{int(city['Orders']):,}",
            ),
        ))

    # ---------------------------------------------------------- orders and fulfilment
    channels = fulfilment_service.channel_frame(view).set_index("Segment")
    if has_cancellations:
        insights.append(_insight(
            "cancellation-rate", "Orders and fulfilment", say("Cancellation rate"),
            pct(overview["cancellation_rate_pct"]),
            say(
                "{cancelled} of {placed} order lines were cancelled before shipping.",
                cancelled=f"{overview['cancelled_lines']:,}", placed=f"{lines_placed:,}",
            ),
        ))
    if can["channel"] and len(channels) >= 2:
        largest = channels.iloc[0]
        if has_cancellations:
            detail = say(
                "{share} of gross revenue; {rate} of its order lines were cancelled.",
                share=pct(largest["RevenuePct"]), rate=pct(largest["CancellationRatePct"]),
            )
        else:
            detail = say("{share} of gross revenue.", share=pct(largest["RevenuePct"]))
        insights.append(_insight(
            "top-channel", "Orders and fulfilment", say("Largest {channel}", channel=say.lower(channel_label)),
            say.word(str(largest.name)), detail,
        ))
    recorded_gross = channels.loc[~channels.index.isin(silent), "GrossRevenue"].sum()
    if has_returns:
        returned, billed = cash(-overview["returns_value"]), cash(recorded_gross)
        if silent:
            detail = say(
                "{returned} of {billed} billed came back. The data does not record returns for: {names}.",
                returned=returned, billed=billed, names=names(silent),
            )
        else:
            detail = say("{returned} of {billed} billed came back.", returned=returned, billed=billed)
        insights.append(_insight(
            "return-rate", "Orders and fulfilment",
            say("Return rate where returns are recorded") if silent else say("Return rate"),
            pct(overview["recorded_return_rate_pct"]), detail,
        ))
    day_types = sales_analysis.weekday_weekend_summary(view.sales).set_index("DayType")
    if {"Weekday", "Weekend"} <= set(day_types.index):
        weekday, weekend = day_types.loc["Weekday"], day_types.loc["Weekend"]
        insights.append(_insight(
            "weekend", "Time", say("Weekend revenue per day"), cash(weekend["RevenuePerTradingDay"]),
            say("Compared with {weekday} on an average weekday.", weekday=cash(weekday["RevenuePerTradingDay"])),
        ))

    # ---------------------------------------------------------- recommendations
    cancellation_rate = overview["cancellation_rate_pct"]
    if lines_placed >= MIN_LINES and cancellation_rate >= CANCELLATION_RATE:
        evidence = [say(
            "{rate} of {placed} order lines were cancelled before shipping",
            rate=pct(cancellation_rate), placed=f"{lines_placed:,}",
        )]
        large_channels = channels[channels["LinesPlaced"] >= MIN_LINES]
        if can["channel"] and len(large_channels) >= 2:
            high = large_channels.loc[large_channels["CancellationRatePct"].idxmax()]
            low = large_channels.loc[large_channels["CancellationRatePct"].idxmin()]
            if high["CancellationRatePct"] - low["CancellationRatePct"] >= CHANNEL_GAP_POINTS:
                evidence.append(say(
                    "{high}: {high_rate} of order lines cancelled; {low}: {low_rate}",
                    high=say.word(str(high.name)), high_rate=pct(high["CancellationRatePct"]),
                    low=say.word(str(low.name)), low_rate=pct(low["CancellationRatePct"]),
                ))
        recommendations.append(_recommendation(
            "cancellations", "High", say("Find out why orders are cancelled before shipping"),
            say("Cancelled lines are demand that was won and then lost. The data does not record a reason, so "
                "the first step is to capture one (out of stock, buyer changed mind, delivery time)."),
            evidence,
        ))

    recorded_lines = int(channels.loc[~channels.index.isin(silent), "LinesPlaced"].sum())
    if has_returns and recorded_lines >= MIN_LINES and overview["recorded_return_rate_pct"] >= RETURN_RATE:
        evidence = [say(
            "{rate} of {billed} billed was returned ({returned})",
            rate=pct(overview["recorded_return_rate_pct"]), billed=cash(recorded_gross),
            returned=cash(-overview["returns_value"]),
        )]
        if can["category"]:
            by_category = sales_analysis.returns_by(view.sales, view.returns, "Category", silent)
            worst = by_category[by_category["UnitsSold"] >= MIN_LINES].nlargest(1, "ReturnRatePct")
            if len(worst):
                row = worst.iloc[0]
                evidence.append(say(
                    "Highest among large categories: {category} at {rate}",
                    category=say.word(row["Category"]), rate=pct(row["ReturnRatePct"]),
                ))
        recommendations.append(_recommendation(
            "returns", "High", say("Reduce returns"),
            say("Each returned order costs shipping both ways and may not be resaleable. The data shows where "
                "returns are, not why, so the reasons have to be collected first."),
            evidence,
        ))

    present_silent = channels.loc[channels.index.isin(silent)]
    if len(present_silent) and present_silent["GrossRevenue"].sum() > 0:
        recommendations.append(_recommendation(
            "missing-return-data", "Medium",
            say("Add return data for {names} orders", names=names(present_silent.index)),
            say("The file never shows a return for these orders although returns are common elsewhere, so net "
                "revenue is overstated by whatever their returns are. A returns report for them would close the gap."),
            [say(
                "{share} of gross revenue ({revenue}) has no return information",
                share=pct(present_silent["RevenuePct"].sum()), revenue=cash(present_silent["GrossRevenue"].sum()),
            )],
        ))

    if len(complete) >= DECLINE_MIN_MONTHS and complete["RevenuePerDay"].is_monotonic_decreasing:
        recommendations.append(_recommendation(
            "declining-revenue", "High", say("Investigate the fall in daily revenue"),
            say("Net revenue per trading day fell in every full month of the selection. A short period cannot "
                "separate a seasonal dip from a real decline, so compare with the same months of another year."),
            [say("{month}: {revenue} per day", month=say.month(row["Label"]), revenue=cash(row["RevenuePerDay"]))
             for _, row in complete.iterrows()],
        ))

    if can["product"] and len(products) >= MIN_PRODUCTS and headlines["top_revenue_pct"] >= PRODUCT_CONCENTRATION_SHARE:
        recommendations.append(_recommendation(
            "core-range", "Medium", say("Keep the best-selling products in stock"),
            say("A small part of the range carries most of the revenue, so a stock-out on one of these products "
                "costs far more than one on an average product."),
            [say("The top {count} products (20% of the range) generate {share} of net revenue",
                 count=f"{headlines['top_count']:,}", share=pct(headlines["top_revenue_pct"])),
             say("Best seller: {product} with {revenue}",
                 product=top_product["Product"], revenue=cash(top_product["NetRevenue"]))],
        ))

    if (can["category"] and len(view.sales) >= MIN_LINES and len(categories) >= 2
            and top_category["NetRevenuePct"] >= CATEGORY_DEPENDENCE_SHARE):
        second = categories.iloc[1]
        recommendations.append(_recommendation(
            "category-dependence", "Medium",
            say("Watch the dependence on the {category} category", category=say.word(top_category["Category"])),
            say("When one category is this large, a change in its demand or pricing moves the whole business."),
            [say("{name}: {share} of net revenue",
                 name=say.word(top_category["Category"]), share=pct(top_category["NetRevenuePct"])),
             say("{name}: {share}", name=say.word(second["Category"]), share=pct(second["NetRevenuePct"]))],
        ))

    if (can["variant"] and len(view.sales) >= MIN_LINES and len(variants) > TOP_VARIANTS
            and top_variant_share >= TOP_VARIANT_SHARE):
        recommendations.append(_recommendation(
            "variant-mix", "Low",
            say("Weight stock towards the {variants} that sell", variants=say.plural(variant_label)),
            say("Buying equal quantities of every {variant} leaves the popular ones short and the others unsold.",
                variant=say.lower(variant_label)),
            [say("{name}: {share} of units", name=row["Size"], share=pct(row["UnitsPct"]))
             for _, row in top_variants.iterrows()],
        ))

    if compare_regions and len(known_regions) >= MIN_REGIONS:
        top_regions = known_regions.head(TOP_REGIONS)
        if top_regions["NetRevenuePct"].sum() >= TOP_REGION_SHARE:
            recommendations.append(_recommendation(
                "region-focus", "Medium",
                say("Prioritise the largest {regions} for delivery speed and advertising",
                    regions=say.plural(region_label, oblique=True)),
                say("Half of the revenue comes from a handful of {regions}, so improvements there reach most buyers.",
                    regions=say.plural(region_label, oblique=True)),
                [say("{name}: {share} of net revenue", name=row["State"], share=pct(row["NetRevenuePct"]))
                 for _, row in top_regions.iterrows()],
            ))
        region_rates = sales_analysis.cancellation_rate(view.sales, view.cancelled, "State").drop(index="Unknown", errors="ignore")
        large = region_rates[region_rates["LinesPlaced"] >= MIN_LINES]
        high = large[large["CancellationRatePct"] >= cancellation_rate + REGION_GAP_POINTS]
        if has_cancellations and len(high):
            high = high.nlargest(3, "CancellationRatePct").rename_axis("State").reset_index()
            recommendations.append(_recommendation(
                "region-cancellations", "Medium",
                say("Review delivery to the {regions} with the most cancellations", regions=say.plural(region_label, oblique=True)),
                say("These {regions} cancel at least {points} percentage points more often than the overall rate of {rate}.",
                    regions=say.plural(region_label, oblique=True), points=f"{REGION_GAP_POINTS:.0f}", rate=pct(cancellation_rate)),
                [say("{name}: {rate} of order lines cancelled", name=row["State"], rate=pct(row["CancellationRatePct"]))
                 for _, row in high.iterrows()],
            ))

    customer_types = fulfilment_service.customer_type_frame(view).set_index("Segment")
    if BUSINESS in customer_types.index and CONSUMER in customer_types.index:
        business, consumer = customer_types.loc[BUSINESS], customer_types.loc[CONSUMER]
        if (business["Orders"] >= MIN_B2B_ORDERS and business["RevenuePct"] < B2B_SHARE
                and business["AvgOrderValue"] >= B2B_ORDER_VALUE_UPLIFT * consumer["AvgOrderValue"]):
            evidence = [
                say("B2B is {share} of gross revenue from {orders} orders",
                    share=pct(business["RevenuePct"]), orders=f"{int(business['Orders']):,}"),
                say("Average order {business} vs {consumer} for consumers",
                    business=cash(business["AvgOrderValue"]), consumer=cash(consumer["AvgOrderValue"])),
            ]
            if has_cancellations:
                evidence.append(say(
                    "Cancellation rate {business} vs {consumer}",
                    business=pct(business["CancellationRatePct"]), consumer=pct(consumer["CancellationRatePct"]),
                ))
            recommendations.append(_recommendation(
                "b2b", "Low", say("Test whether business buyers can be grown"),
                say("Business orders are a very small share of revenue but have a higher average value."),
                evidence,
            ))

    payload["insights"] = insights
    payload["recommendations"] = recommendations
    return payload


def build_report_markdown(view: AnalyticsView, lang: str = "en") -> str:
    """The insights and recommendations as a downloadable Markdown report."""
    data = build_insights(view, lang)
    say = Wording(lang)
    filters = view.filters
    scope = [
        say("Period: {start} to {end}",
            start=filters.start_date or say("start of data"), end=filters.end_date or say("end of data")),
        say("Dataset: {name}", name=view.profile.name),
        f"{say.word(view.profile.label('region'))}: {filters.region or say.word('All')}",
        say("Generated: {time} UTC", time=f"{data['generated_at']:%Y-%m-%d %H:%M}"),
    ]
    lines = [say("# E-commerce Analytics Report"), "", *[f"- {item}" for item in scope], ""]
    if not data["insights"]:
        lines.append(say("No sales match the selected filters."))
        return "\n".join(lines)

    lines += [say("## Insights"), ""]
    category = None
    for insight in data["insights"]:
        if insight["category"] != category:
            category = insight["category"]
            lines += [f"### {say.word(category)}", ""]
        lines.append(say(
            "- **{title}: {value}.** {description}",
            title=insight["title"], value=insight["value"], description=insight["description"],
        ))
    lines += ["", say("## Recommendations"), ""]
    if not data["recommendations"]:
        lines.append(say("No recommendation rule was triggered for this selection."))
    for index, item in enumerate(data["recommendations"], start=1):
        lines.append(say(
            "{number}. **{title}** ({priority} priority). {rationale}",
            number=index, title=item["title"], priority=say.word(item["priority"]), rationale=item["rationale"],
        ))
        lines += [f"   - {evidence}" for evidence in item["evidence"]]
    lines += ["", say("_All figures are calculated from the dataset for the selected filters. Net revenue is gross "
                      "sales minus returns._"), ""]
    return "\n".join(lines)
