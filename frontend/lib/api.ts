import type {
  CopilotChatResponse,
  EventComparison,
  EventOut,
  ExploreBreakdown,
  FilterOptions,
  HealthResponse,
  OverviewResponse,
  Paginated,
  ProblemDetail,
  ProblemOut,
  ProblemsAnalyticsResponse,
  ProductDetail,
  ProductOut,
  SearchResponse,
  SourceDetail,
  SourceInfo,
  SourcesResponse,
  ThemeAnalytics,
  ThemeDetail,
  ThemesAnalyticsResponse,
  TrendsResponse,
} from "@/types/api";

const RAW = process.env.NEXT_PUBLIC_API_URL;

/**
 * Base URL of the backend. In production it must come from NEXT_PUBLIC_API_URL; the localhost
 * fallback applies to `next dev` only, so no localhost URL is ever used in a production build.
 */
export const API_URL: string =
  RAW && RAW.trim()
    ? RAW.trim().replace(/\/+$/, "")
    : process.env.NODE_ENV === "development"
      ? "http://localhost:8000"
      : "";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export type Params = Record<string, string | number | boolean | null | undefined>;

type RequestOptions = {
  params?: Params;
  method?: "GET" | "POST";
  body?: unknown;
  timeoutMs?: number;
};

function buildUrl(path: string, params?: Params): string {
  const url = new URL(API_URL + path);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value === undefined || value === null || value === "") continue;
      url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  if (!API_URL) {
    throw new ApiError(
      "NEXT_PUBLIC_API_URL is not set. Add it to the frontend environment variables.",
      0,
    );
  }
  const controller = new AbortController();
  // Generous timeout: a free Render service can take about a minute to wake from idle.
  const timer = setTimeout(() => controller.abort(), options.timeoutMs ?? 60_000);
  try {
    const response = await fetch(buildUrl(path, options.params), {
      method: options.method ?? "GET",
      headers: options.body ? { "Content-Type": "application/json" } : undefined,
      body: options.body ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
    if (!response.ok) {
      let detail = `Request failed (HTTP ${response.status})`;
      try {
        const data = (await response.json()) as { detail?: unknown };
        if (typeof data.detail === "string") detail = data.detail;
      } catch {
        // response had no JSON body; keep the generic message
      }
      throw new ApiError(detail, response.status);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(
        "The API took too long to respond. On the free Render tier the first request after idle can take up to a minute; try again.",
        0,
      );
    }
    throw new ApiError(
      "Could not reach the API. Check that the backend is running and NEXT_PUBLIC_API_URL is correct.",
      0,
    );
  } finally {
    clearTimeout(timer);
  }
}

const enc = encodeURIComponent;

export const api = {
  health: () => apiFetch<HealthResponse>("/health"),
  products: () => apiFetch<ProductOut[]>("/api/products"),
  product: (id: string) => apiFetch<ProductDetail>(`/api/products/${enc(id)}`),
  overview: (product: string) =>
    apiFetch<OverviewResponse>("/api/analytics/overview", { params: { product } }),
  trends: (product: string, days: number) =>
    apiFetch<TrendsResponse>("/api/analytics/trends", { params: { product, days } }),
  sourcesAnalytics: (product: string) =>
    apiFetch<SourcesResponse>("/api/analytics/sources", { params: { product } }),
  themesAnalytics: (product: string) =>
    apiFetch<ThemesAnalyticsResponse>("/api/analytics/themes", { params: { product } }),
  problemsAnalytics: (product: string) =>
    apiFetch<ProblemsAnalyticsResponse>("/api/analytics/problems", { params: { product } }),
  themes: (product: string) => apiFetch<ThemeAnalytics[]>("/api/themes", { params: { product } }),
  theme: (id: string) => apiFetch<ThemeDetail>(`/api/themes/${enc(id)}`),
  exploreTheme: (id: string) => apiFetch<ExploreBreakdown>(`/api/explore/theme/${enc(id)}`),
  exploreProblem: (id: string) => apiFetch<ExploreBreakdown>(`/api/explore/problem/${enc(id)}`),
  problems: (params: Params) => apiFetch<Paginated<ProblemOut>>("/api/problems", { params }),
  problem: (id: string) => apiFetch<ProblemDetail>(`/api/problems/${enc(id)}`),
  search: (params: Params) => apiFetch<SearchResponse>("/api/search", { params }),
  events: (params: Params) => apiFetch<Paginated<EventOut>>("/api/events", { params }),
  eventComparison: (id: string, windowDays: number) =>
    apiFetch<EventComparison>(`/api/events/${enc(id)}/comparison`, {
      params: { window_days: windowDays },
    }),
  sourceList: (product: string) =>
    apiFetch<SourceInfo[]>("/api/sources", { params: { product } }),
  sourceDetail: (name: string, product: string, days: number) =>
    apiFetch<SourceDetail>(`/api/sources/${enc(name)}/detail`, { params: { product, days } }),
  filters: (product: string) =>
    apiFetch<FilterOptions>("/api/filters", { params: { product } }),
  copilot: (message: string, product: string) =>
    apiFetch<CopilotChatResponse>("/api/copilot/chat", {
      method: "POST",
      body: { message, product },
    }),
};