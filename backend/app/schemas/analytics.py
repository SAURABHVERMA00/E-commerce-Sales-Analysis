"""Pydantic response models. They define the API contract shown in Swagger UI
and mirrored by the TypeScript interfaces in frontend/src/types/api.ts.

Money is in the active dataset's currency (see /api/meta). "Net" always means
gross sales minus returns. Some files record returns for only part of the
business; rates then cover the channels that do record them.
"""

from datetime import date, datetime

from pydantic import BaseModel, Field


class AppliedFilters(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    region: str | None = Field(None, description="A region from /api/meta, or null for all")


class FilteredResponse(BaseModel):
    filters: AppliedFilters


# ---------------------------------------------------------------- meta
class DataQualityRow(BaseModel):
    record_type: str
    rows: int
    value: float | None
    pct_of_raw_rows: float


class DatasetInfo(BaseModel):
    name: str
    source_file: str
    created_at: datetime | None
    raw_rows: int | None
    currency: str
    currency_symbol: str
    labels: dict[str, str] = Field(description="Display names for region, channel, variant, product and city")
    capabilities: dict[str, bool] = Field(description="Which optional analyses the dataset supports")
    columns: dict[str, str] = Field(description="Role -> column of the uploaded file")
    channels_without_return_data: list[str]


class MetaResponse(BaseModel):
    dataset: DatasetInfo
    min_date: date
    max_date: date
    regions: list[str] = Field(description="Regions ordered by gross revenue, largest first")
    categories: list[str] = Field(description="Product categories ordered by gross revenue")
    currency: str
    sales_rows: int = Field(description="Billed order lines (shipped or in progress)")
    returns_rows: int
    cancelled_rows: int
    loaded_at: datetime
    data_quality: list[DataQualityRow]


class RefreshResponse(BaseModel):
    status: str
    loaded_at: datetime
    sales_rows: int


# ---------------------------------------------------------------- overview
class OverviewResponse(FilteredResponse):
    total_revenue: float = Field(description="Net revenue: gross sales minus returned orders")
    gross_revenue: float
    returns_value: float
    return_rate_pct: float = Field(description="Returns as a share of all gross revenue")
    recorded_return_rate_pct: float = Field(description="Returns as a share of gross revenue on channels that record returns")
    total_orders: int
    order_lines: int
    units_sold: float
    net_units: float
    total_products: int
    total_skus: int
    total_categories: int
    total_regions: int
    average_order_value: float
    median_order_value: float
    avg_units_per_order: float
    avg_selling_price: float
    cancelled_lines: int
    cancellation_rate_pct: float = Field(description="Cancelled lines as a share of all order lines placed")
    business_revenue_pct: float
    revenue_without_return_data_pct: float
    top_channel: str | None
    top_channel_revenue_pct: float


# ---------------------------------------------------------------- sales
class MonthRow(BaseModel):
    month: str = Field(description="YYYY-MM")
    label: str
    gross_revenue: float
    returns_value: float
    net_revenue: float
    orders: int
    average_order_value: float
    median_order_value: float
    trading_days: int
    is_partial: bool = Field(description="True when the month has fewer than 15 trading days")
    revenue_per_day: float
    cancellation_rate_pct: float | None
    net_revenue_growth_pct: float | None


class MonthlySalesResponse(FilteredResponse):
    months: list[MonthRow]


class RegionRow(BaseModel):
    region: str
    gross_revenue: float
    net_revenue: float
    revenue_share_pct: float
    orders: int
    cities: int
    average_order_value: float
    cancelled_lines: int | None
    cancellation_rate_pct: float | None


class CityRow(BaseModel):
    city: str
    region: str
    net_revenue: float
    revenue_share_pct: float
    orders: int


class RegionSalesResponse(FilteredResponse):
    regions: list[RegionRow]
    cities: list[CityRow] = Field(description="Top cities by net revenue")


class DailyRow(BaseModel):
    date: date
    gross_revenue: float
    net_revenue: float
    orders: int
    net_revenue_7d_avg: float


class WeekdayRow(BaseModel):
    day: str
    gross_revenue: float
    orders: int
    trading_days: int
    revenue_per_trading_day: float
    orders_per_trading_day: float
    average_order_value: float


class DayTypeRow(BaseModel):
    day_type: str
    gross_revenue: float
    revenue_share_pct: float
    orders: int
    trading_days: int
    revenue_per_trading_day: float
    orders_per_trading_day: float
    average_order_value: float


class SalesTrendsResponse(FilteredResponse):
    daily: list[DailyRow]
    weekday: list[WeekdayRow]
    day_type: list[DayTypeRow]


class OrderValueBucket(BaseModel):
    label: str
    lower: float
    upper: float | None
    orders: int
    order_share_pct: float
    revenue: float
    revenue_share_pct: float


class OrderValueDistributionResponse(FilteredResponse):
    mean_order_value: float
    median_order_value: float
    buckets: list[OrderValueBucket]


# ---------------------------------------------------------------- products
class ProductRow(BaseModel):
    rank: int = Field(description="Rank by net revenue within the current filters")
    product_code: str
    product: str = Field(description="Display name of the product")
    category: str
    units_sold: float
    units_returned: float
    net_units: float
    gross_revenue: float
    returns_value: float
    net_revenue: float
    revenue_share_pct: float
    cumulative_revenue_share_pct: float
    orders: int
    sizes: int
    avg_unit_price: float | None


class TopProductsResponse(FilteredResponse):
    sort_by: str
    products: list[ProductRow]


class ProductSummary(BaseModel):
    total_products: int
    total_net_revenue: float
    top20_count: int
    top20_revenue_share_pct: float
    products_for_80pct_revenue: int
    products_for_80pct_revenue_share_pct: float


class ContributionPoint(BaseModel):
    product_pct: float
    revenue_pct: float


class ProductPerformanceResponse(FilteredResponse):
    total: int = Field(description="Products matching the search and category, before pagination")
    limit: int
    offset: int
    sort_by: str
    order: str
    category: str | None
    summary: ProductSummary | None
    contribution_curve: list[ContributionPoint]
    products: list[ProductRow]


class CategoryRow(BaseModel):
    category: str
    gross_revenue: float
    net_revenue: float
    revenue_share_pct: float
    units_sold: float
    orders: int
    products: int
    avg_unit_price: float | None
    cancellation_rate_pct: float | None
    recorded_return_rate_pct: float | None


class VariantRow(BaseModel):
    variant: str
    units_sold: float
    units_share_pct: float
    net_revenue: float
    revenue_share_pct: float


class CategoryBreakdownResponse(FilteredResponse):
    categories: list[CategoryRow]
    variants: list[VariantRow]


# ---------------------------------------------------------------- fulfilment
class FulfilmentKpis(BaseModel):
    lines_placed: int = Field(description="Billed lines plus cancelled lines")
    billed_lines: int
    cancelled_lines: int
    cancellation_rate_pct: float
    cancelled_value_recorded: float = Field(description="Value of the cancelled lines that have an amount")
    cancelled_lines_with_value: int
    returned_lines: int
    returns_value: float
    recorded_billed_lines: int = Field(description="Billed lines on channels that record returns")
    recorded_return_rate_pct: float


class StatusRow(BaseModel):
    status: str
    lines: int
    lines_share_pct: float
    value: float | None


class SegmentRow(BaseModel):
    segment: str
    gross_revenue: float
    revenue_share_pct: float
    orders: int
    average_order_value: float | None
    lines_placed: int
    cancelled_lines: int
    cancellation_rate_pct: float
    returns_value: float
    return_rate_pct: float | None = Field(description="Null where returns are not recorded")


class FulfilmentSummaryResponse(FilteredResponse):
    kpis: FulfilmentKpis | None
    statuses: list[StatusRow]
    channels: list[SegmentRow] = Field(description="One row per sales or fulfilment channel")
    customer_types: list[SegmentRow] = Field(description="One row per customer type")


class DailyCancellationRow(BaseModel):
    date: date
    lines_placed: int
    cancelled_lines: int
    cancellation_rate_pct: float
    cancellation_rate_7d_pct: float


class RateRow(BaseModel):
    name: str
    lines_placed: int
    cancelled_lines: int
    cancellation_rate_pct: float


class ReturnRateRow(BaseModel):
    name: str
    gross_revenue: float
    units_sold: float
    returns_value: float
    return_rate_pct: float


class CancellationsResponse(FilteredResponse):
    daily: list[DailyCancellationRow]
    by_category: list[RateRow]
    by_region: list[RateRow]
    returns_by_category: list[ReturnRateRow] = Field(description="Channels that record returns only")


# ---------------------------------------------------------------- insights
class Insight(BaseModel):
    id: str
    category: str
    title: str
    value: str
    description: str


class Recommendation(BaseModel):
    id: str
    priority: str
    title: str
    rationale: str
    evidence: list[str]


class InsightsResponse(FilteredResponse):
    generated_at: datetime
    insights: list[Insight]
    recommendations: list[Recommendation]
