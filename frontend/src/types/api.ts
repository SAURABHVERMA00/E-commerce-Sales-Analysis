/**
 * TypeScript mirror of the backend response schemas
 * (backend/app/schemas/analytics.py). Money is in the active dataset's currency.
 */

export interface AppliedFilters {
  start_date: string | null;
  end_date: string | null;
  region: string | null;
}

interface Filtered {
  filters: AppliedFilters;
}

export type SortOrder = "asc" | "desc";

// ------------------------------------------------------------------ meta
export interface DataQualityRow {
  record_type: string;
  rows: number;
  value: number | null;
  pct_of_raw_rows: number;
}

export interface DatasetCapabilities {
  order_id: boolean;
  quantity: boolean;
  product: boolean;
  category: boolean;
  variant: boolean;
  region: boolean;
  city: boolean;
  channel: boolean;
  status: boolean;
  customer_type: boolean;
  returns: boolean;
  cancellations: boolean;
}

export interface DatasetLabels {
  region: string;
  channel: string;
  variant: string;
  product: string;
  city: string;
}

/** The dataset the dashboard is showing: where it came from and what it can support. */
export interface DatasetInfo {
  name: string;
  source_file: string;
  created_at: string | null;
  raw_rows: number | null;
  currency: string;
  currency_symbol: string;
  labels: DatasetLabels;
  capabilities: DatasetCapabilities;
  columns: Record<string, string>;
  channels_without_return_data: string[];
}

export interface MetaResponse {
  dataset: DatasetInfo;
  min_date: string;
  max_date: string;
  regions: string[];
  categories: string[];
  currency: string;
  sales_rows: number;
  returns_rows: number;
  cancelled_rows: number;
  loaded_at: string;
  data_quality: DataQualityRow[];
}

export interface RefreshResponse {
  status: string;
  loaded_at: string;
  sales_rows: number;
}

// ------------------------------------------------------------------ overview
export interface OverviewResponse extends Filtered {
  total_revenue: number;
  gross_revenue: number;
  returns_value: number;
  return_rate_pct: number;
  recorded_return_rate_pct: number;
  total_orders: number;
  order_lines: number;
  units_sold: number;
  net_units: number;
  total_products: number;
  total_skus: number;
  total_categories: number;
  total_regions: number;
  average_order_value: number;
  median_order_value: number;
  avg_units_per_order: number;
  avg_selling_price: number;
  cancelled_lines: number;
  cancellation_rate_pct: number;
  business_revenue_pct: number;
  revenue_without_return_data_pct: number;
  top_channel: string | null;
  top_channel_revenue_pct: number;
}

// ------------------------------------------------------------------ sales
export interface MonthlyPoint {
  month: string;
  label: string;
  gross_revenue: number;
  returns_value: number;
  net_revenue: number;
  orders: number;
  average_order_value: number;
  median_order_value: number;
  trading_days: number;
  is_partial: boolean;
  revenue_per_day: number;
  cancellation_rate_pct: number | null;
  net_revenue_growth_pct: number | null;
}

export interface MonthlySalesResponse extends Filtered {
  months: MonthlyPoint[];
}

export interface RegionRow {
  region: string;
  gross_revenue: number;
  net_revenue: number;
  revenue_share_pct: number;
  orders: number;
  cities: number;
  average_order_value: number;
  cancelled_lines: number | null;
  cancellation_rate_pct: number | null;
}

export interface CityRow {
  city: string;
  region: string;
  net_revenue: number;
  revenue_share_pct: number;
  orders: number;
}

export interface RegionSalesResponse extends Filtered {
  regions: RegionRow[];
  cities: CityRow[];
}

export interface DailyPoint {
  date: string;
  gross_revenue: number;
  net_revenue: number;
  orders: number;
  net_revenue_7d_avg: number;
}

export interface WeekdayPoint {
  day: string;
  gross_revenue: number;
  orders: number;
  trading_days: number;
  revenue_per_trading_day: number;
  orders_per_trading_day: number;
  average_order_value: number;
}

export interface DayTypePoint {
  day_type: string;
  gross_revenue: number;
  revenue_share_pct: number;
  orders: number;
  trading_days: number;
  revenue_per_trading_day: number;
  orders_per_trading_day: number;
  average_order_value: number;
}

export interface SalesTrendsResponse extends Filtered {
  daily: DailyPoint[];
  weekday: WeekdayPoint[];
  day_type: DayTypePoint[];
}

export interface OrderValueBucket {
  label: string;
  lower: number;
  upper: number | null;
  orders: number;
  order_share_pct: number;
  revenue: number;
  revenue_share_pct: number;
}

export interface OrderValueDistributionResponse extends Filtered {
  mean_order_value: number;
  median_order_value: number;
  buckets: OrderValueBucket[];
}

// ------------------------------------------------------------------ products
export type TopProductSort = "revenue" | "quantity";
export type ProductSort = "revenue" | "quantity" | "orders" | "avg_unit_price" | "returns" | "product" | "category";

export interface ProductRow {
  rank: number;
  product_code: string;
  product: string;
  category: string;
  units_sold: number;
  units_returned: number;
  net_units: number;
  gross_revenue: number;
  returns_value: number;
  net_revenue: number;
  revenue_share_pct: number;
  cumulative_revenue_share_pct: number;
  orders: number;
  sizes: number;
  avg_unit_price: number;
}

export interface TopProductsResponse extends Filtered {
  sort_by: TopProductSort;
  products: ProductRow[];
}

export interface ProductSummary {
  total_products: number;
  total_net_revenue: number;
  top20_count: number;
  top20_revenue_share_pct: number;
  products_for_80pct_revenue: number;
  products_for_80pct_revenue_share_pct: number;
}

export interface ContributionPoint {
  product_pct: number;
  revenue_pct: number;
}

export interface ProductPerformanceResponse extends Filtered {
  total: number;
  limit: number;
  offset: number;
  sort_by: ProductSort;
  order: SortOrder;
  category: string | null;
  summary: ProductSummary | null;
  contribution_curve: ContributionPoint[];
  products: ProductRow[];
}

export interface CategoryRow {
  category: string;
  gross_revenue: number;
  net_revenue: number;
  revenue_share_pct: number;
  units_sold: number;
  orders: number;
  products: number;
  avg_unit_price: number;
  cancellation_rate_pct: number | null;
  recorded_return_rate_pct: number | null;
}

export interface VariantRow {
  variant: string;
  units_sold: number;
  units_share_pct: number;
  net_revenue: number;
  revenue_share_pct: number;
}

export interface CategoryBreakdownResponse extends Filtered {
  categories: CategoryRow[];
  variants: VariantRow[];
}

// ------------------------------------------------------------------ fulfilment
export interface FulfilmentKpis {
  lines_placed: number;
  billed_lines: number;
  cancelled_lines: number;
  cancellation_rate_pct: number;
  cancelled_value_recorded: number;
  cancelled_lines_with_value: number;
  returned_lines: number;
  returns_value: number;
  recorded_billed_lines: number;
  recorded_return_rate_pct: number;
}

export interface StatusRow {
  status: string;
  lines: number;
  lines_share_pct: number;
  value: number | null;
}

export interface SegmentRow {
  segment: string;
  gross_revenue: number;
  revenue_share_pct: number;
  orders: number;
  average_order_value: number | null;
  lines_placed: number;
  cancelled_lines: number;
  cancellation_rate_pct: number;
  returns_value: number;
  /** Null where the data does not record returns. */
  return_rate_pct: number | null;
}

export interface FulfilmentSummaryResponse extends Filtered {
  kpis: FulfilmentKpis | null;
  statuses: StatusRow[];
  channels: SegmentRow[];
  customer_types: SegmentRow[];
}

export interface DailyCancellationPoint {
  date: string;
  lines_placed: number;
  cancelled_lines: number;
  cancellation_rate_pct: number;
  cancellation_rate_7d_pct: number;
}

export interface RateRow {
  name: string;
  lines_placed: number;
  cancelled_lines: number;
  cancellation_rate_pct: number;
}

export interface ReturnRateRow {
  name: string;
  gross_revenue: number;
  units_sold: number;
  returns_value: number;
  return_rate_pct: number;
}

export interface CancellationsResponse extends Filtered {
  daily: DailyCancellationPoint[];
  by_category: RateRow[];
  by_region: RateRow[];
  returns_by_category: ReturnRateRow[];
}

// ------------------------------------------------------------------ insights
export interface Insight {
  id: string;
  category: string;
  title: string;
  value: string;
  description: string;
}

export interface Recommendation {
  id: string;
  priority: "High" | "Medium" | "Low";
  title: string;
  rationale: string;
  evidence: string[];
}

export interface InsightsResponse extends Filtered {
  generated_at: string;
  insights: Insight[];
  recommendations: Recommendation[];
}

// ------------------------------------------------------------------ dataset upload
export interface RoleInfo {
  key: string;
  label: string;
  description: string;
  kind: "date" | "number" | "text";
}

export interface ColumnInfo {
  name: string;
  filled_pct: number;
  distinct: number;
  samples: string[];
}

export interface StatusValue {
  value: string;
  rows: number;
  group: string;
}

/** How the columns of an uploaded file map onto the roles the analysis understands. */
export interface DatasetProfile {
  name: string;
  source_file: string;
  columns: Record<string, string>;
  date_format: string | null;
  currency: string;
  labels: Record<string, string>;
  status_groups: Record<string, string>;
  remove_duplicates: boolean;
  ignore_columns: string[];
}

export interface InspectResponse {
  upload_id: string;
  filename: string;
  rows: number;
  columns: ColumnInfo[];
  roles: RoleInfo[];
  status_group_options: string[];
  currency_options: string[];
  date_format_options: string[];
  suggestion: DatasetProfile;
  status_values: StatusValue[];
  problems: string[];
  /** Things to know about a fetch from a store; empty for an uploaded file. */
  notes: string[];
}

export interface ConnectorField {
  key: string;
  label: string;
  kind: "text" | "secret" | "select" | "date";
  required: boolean;
  placeholder: string;
  help: string;
  default: string;
  options: { value: string; label: string }[];
}

export interface ConnectorInfo {
  key: string;
  name: string;
  description: string;
  fields: ConnectorField[];
}

/** The saved store connection. The API never returns the key or token. */
export interface ConnectionStatus {
  connected: boolean;
  syncing: boolean;
  auto_sync_choices: number[];
  connector: string | null;
  connector_name: string | null;
  source: string | null;
  connected_at: string | null;
  last_sync_at: string | null;
  last_sync_status: "ok" | "failed" | null;
  last_error: string | null;
  auto_sync_minutes: number;
}

export interface ActivateResponse {
  status: string;
  dataset: DatasetInfo;
  sales_rows: number;
  returns_rows: number;
  cancelled_rows: number;
  data_quality: DataQualityRow[];
}
