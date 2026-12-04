import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api, type Params } from "@/lib/api";

export function useHealth() {
  return useQuery({ queryKey: ["health"], queryFn: api.health, retry: 0 });
}

export function useProductDetail(id: string) {
  return useQuery({ queryKey: ["product", id], queryFn: () => api.product(id) });
}

export function useOverview(slug: string) {
  return useQuery({ queryKey: ["overview", slug], queryFn: () => api.overview(slug) });
}

export function useTrends(slug: string, days: number) {
  return useQuery({
    queryKey: ["trends", slug, days],
    queryFn: () => api.trends(slug, days),
    placeholderData: keepPreviousData,
  });
}

export function useAllProblems(slug: string) {
  return useQuery({
    queryKey: ["problems-all", slug],
    queryFn: () => api.problemsAnalytics(slug),
  });
}

export function useProblems(params: Params) {
  return useQuery({
    queryKey: ["problems", params],
    queryFn: () => api.problems(params),
    placeholderData: keepPreviousData,
  });
}

export function useProblemDetail(id: string | null) {
  return useQuery({
    queryKey: ["problem", id],
    queryFn: () => api.problem(id as string),
    enabled: !!id,
  });
}

export function useProblemExplore(id: string | null) {
  return useQuery({
    queryKey: ["explore-problem", id],
    queryFn: () => api.exploreProblem(id as string),
    enabled: !!id,
  });
}

export function useThemes(slug: string) {
  return useQuery({ queryKey: ["themes", slug], queryFn: () => api.themes(slug) });
}

export function useThemesAnalytics(slug: string) {
  return useQuery({
    queryKey: ["themes-analytics", slug],
    queryFn: () => api.themesAnalytics(slug),
  });
}

export function useThemeDetail(id: string | null) {
  return useQuery({
    queryKey: ["theme", id],
    queryFn: () => api.theme(id as string),
    enabled: !!id,
  });
}

export function useThemeExplore(id: string | null) {
  return useQuery({
    queryKey: ["explore-theme", id],
    queryFn: () => api.exploreTheme(id as string),
    enabled: !!id,
  });
}

export function useSourcesAnalytics(slug: string) {
  return useQuery({
    queryKey: ["sources-analytics", slug],
    queryFn: () => api.sourcesAnalytics(slug),
  });
}

export function useSourceList(slug: string) {
  return useQuery({ queryKey: ["source-list", slug], queryFn: () => api.sourceList(slug) });
}

export function useSourceDetail(name: string | null, slug: string, days: number) {
  return useQuery({
    queryKey: ["source-detail", name, slug, days],
    queryFn: () => api.sourceDetail(name as string, slug, days),
    enabled: !!name,
  });
}

export function useEvents(params: Params) {
  return useQuery({
    queryKey: ["events", params],
    queryFn: () => api.events(params),
    placeholderData: keepPreviousData,
  });
}

export function useAllEvents(slug: string) {
  return useQuery({
    queryKey: ["events-all", slug],
    queryFn: () => api.events({ product: slug, page_size: 100 }),
  });
}

export function useEventComparison(id: string | null, windowDays: number) {
  return useQuery({
    queryKey: ["event-comparison", id, windowDays],
    queryFn: () => api.eventComparison(id as string, windowDays),
    enabled: !!id,
  });
}

export function useFilterOptions(slug: string) {
  return useQuery({ queryKey: ["filters", slug], queryFn: () => api.filters(slug) });
}

export function useSearch(params: Params, enabled = true) {
  return useQuery({
    queryKey: ["search", params],
    queryFn: () => api.search(params),
    placeholderData: keepPreviousData,
    enabled,
  });
}