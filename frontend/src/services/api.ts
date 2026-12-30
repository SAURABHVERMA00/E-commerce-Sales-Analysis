import axios, { AxiosError } from "axios";

import type {
  ActivateResponse,
  CancellationsResponse,
  CategoryBreakdownResponse,
  ConnectionStatus,
  ConnectorInfo,
  DatasetProfile,
  FulfilmentSummaryResponse,
  InsightsResponse,
  InspectResponse,
  MetaResponse,
  MonthlyPoint,
  MonthlySalesResponse,
  OrderValueDistributionResponse,
  OverviewResponse,
  ProductPerformanceResponse,
  ProductSort,
  RefreshResponse,
  SalesTrendsResponse,
  SortOrder,
  StatusValue,
  RegionSalesResponse,
  TopProductSort,
  TopProductsResponse,
} from "../types/api";
import { dateLocale, lang, t } from "../i18n";
import type { FilterParams } from "../types/filters";

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");

const http = axios.create({ baseURL: `${API_BASE_URL}/api`, timeout: 30_000 });

/** An error with a message that is safe to show to the user. */
export class ApiError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function describeDetail(detail: unknown): string | null {
  if (typeof detail === "string") return detail;
  // Dataset uploads report a list of problems the user can fix.
  if (detail && typeof detail === "object" && "problems" in detail && Array.isArray(detail.problems)) {
    return detail.problems.map(String).join(" ");
  }
  // FastAPI validation errors arrive as a list of { loc, msg } objects.
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => (item && typeof item === "object" && "msg" in item ? String(item.msg) : null))
      .filter(Boolean);
    return messages.length ? messages.join("; ") : null;
  }
  return null;
}

function toApiError(error: unknown): Error {
  if (axios.isCancel(error)) return error as Error;
  if (error instanceof AxiosError) {
    if (error.response) {
      const detail = describeDetail((error.response.data as { detail?: unknown } | undefined)?.detail);
      return new ApiError(detail ?? t("The server returned an error ({status}).", { status: error.response.status }), error.response.status);
    }
    return new ApiError(t("Cannot reach the analytics API at {url}. Check that the backend is running.", { url: API_BASE_URL }));
  }
  return error instanceof Error ? error : new ApiError(t("Unexpected error"));
}

type Params = object;

async function post<T>(path: string, body?: unknown, timeout?: number): Promise<T> {
  try {
    return (await http.post<T>(path, body, timeout ? { timeout } : undefined)).data;
  } catch (error) {
    throw toApiError(error);
  }
}

// Reading and cleaning a large file takes longer than an analytics request.
const UPLOAD_TIMEOUT_MS = 10 * 60_000;

async function get<T>(path: string, params?: Params, signal?: AbortSignal): Promise<T> {
  try {
    const response = await http.get<T>(path, { params, signal });
    return response.data;
  } catch (error) {
    throw toApiError(error);
  }
}

export interface PageParams {
  limit?: number;
  offset?: number;
}

const localMonth = new Intl.DateTimeFormat(dateLocale, { month: "short", year: "numeric" });

/** The server labels months in English ("Apr 2022"); in Hindi the label is rebuilt from the month itself. */
function withLocalMonths(response: MonthlySalesResponse): MonthlySalesResponse {
  if (lang === "en") return response;
  const relabel = (point: MonthlyPoint): MonthlyPoint => {
    const [year, month] = point.month.split("-").map(Number);
    return year && month ? { ...point, label: localMonth.format(new Date(year, month - 1, 1)) } : point;
  };
  return { ...response, months: response.months.map(relabel) };
}

export const api = {
  meta: (signal?: AbortSignal) => get<MetaResponse>("/meta", undefined, signal),

  refresh: async (): Promise<RefreshResponse> => {
    try {
      return (await http.post<RefreshResponse>("/refresh")).data;
    } catch (error) {
      throw toApiError(error);
    }
  },

  overview: (filters: FilterParams, signal?: AbortSignal) => get<OverviewResponse>("/overview", filters, signal),

  monthlySales: async (filters: FilterParams, signal?: AbortSignal) =>
    withLocalMonths(await get<MonthlySalesResponse>("/sales/monthly", filters, signal)),
  regionSales: (filters: FilterParams, signal?: AbortSignal) =>
    get<RegionSalesResponse>("/sales/regions", filters, signal),
  salesTrends: (filters: FilterParams, signal?: AbortSignal) =>
    get<SalesTrendsResponse>("/sales/trends", filters, signal),
  orderValueDistribution: (filters: FilterParams, signal?: AbortSignal) =>
    get<OrderValueDistributionResponse>("/sales/order-value-distribution", filters, signal),

  topProducts: (filters: FilterParams, options: { sort_by: TopProductSort; limit?: number }, signal?: AbortSignal) =>
    get<TopProductsResponse>("/products/top", { ...filters, ...options }, signal),
  productPerformance: (
    filters: FilterParams,
    options: PageParams & { sort_by?: ProductSort; order?: SortOrder; search?: string; category?: string },
    signal?: AbortSignal,
  ) => get<ProductPerformanceResponse>("/products/performance", { ...filters, ...options }, signal),

  categoryBreakdown: (filters: FilterParams, signal?: AbortSignal) =>
    get<CategoryBreakdownResponse>("/products/categories", filters, signal),

  fulfilmentSummary: (filters: FilterParams, signal?: AbortSignal) =>
    get<FulfilmentSummaryResponse>("/fulfilment/summary", filters, signal),
  cancellations: (filters: FilterParams, signal?: AbortSignal) =>
    get<CancellationsResponse>("/fulfilment/cancellations", filters, signal),

  insights: (filters: FilterParams, signal?: AbortSignal) => get<InsightsResponse>("/insights", { ...filters, lang }, signal),
  insightsReport: async (filters: FilterParams): Promise<string> => {
    try {
      return (await http.get<string>("/insights/report", { params: { ...filters, lang }, responseType: "text" })).data;
    } catch (error) {
      throw toApiError(error);
    }
  },

  /** Step 1: upload a file and get a suggested column mapping. Nothing changes yet. */
  inspectDataset: (file: File, onProgress?: (fraction: number) => void): Promise<InspectResponse> => {
    const form = new FormData();
    form.append("file", file);
    return http
      .post<InspectResponse>("/datasets/inspect", form, {
        timeout: UPLOAD_TIMEOUT_MS,
        onUploadProgress: (event) => onProgress?.(event.total ? event.loaded / event.total : 0),
      })
      .then((response) => response.data)
      .catch((error: unknown) => {
        throw toApiError(error);
      });
  },
  statusValues: (uploadId: string, column: string) =>
    get<{ status_values: StatusValue[] }>("/datasets/status-values", { upload_id: uploadId, column }),
  /** Step 2: clean the file with the confirmed mapping and switch the dashboard to it. */
  activateDataset: (uploadId: string, profile: DatasetProfile) =>
    post<ActivateResponse>("/datasets/activate", { upload_id: uploadId, profile }, UPLOAD_TIMEOUT_MS),
  useSampleDataset: () => post<ActivateResponse>("/datasets/sample"),

  /** The stores and sources that can be connected, with the fields each one needs. */
  connectors: () => get<ConnectorInfo[]>("/connectors"),
  /** Fetch a store's orders and get a suggested mapping; confirm it with activateDataset. */
  fetchFromStore: (connector: string, config: Record<string, string>) =>
    post<InspectResponse>("/connectors/fetch", { connector, config }, UPLOAD_TIMEOUT_MS),
  connection: () => get<ConnectionStatus>("/connection"),
  syncConnection: () => post<ActivateResponse>("/connection/sync", undefined, UPLOAD_TIMEOUT_MS),
  setAutoSync: (minutes: number) => post<ConnectionStatus>("/connection/auto-sync", { minutes }),
  disconnectStore: () => post<ConnectionStatus>("/connection/disconnect"),
};
