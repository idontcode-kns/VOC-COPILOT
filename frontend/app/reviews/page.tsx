"use client";

import { Search } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent } from "react";

import { Pagination } from "@/components/Pagination";
import { ProductGate } from "@/components/ProductGate";
import { ReviewCard } from "@/components/ReviewCard";
import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  FilterSelect,
  PageHeader,
  Skeleton,
} from "@/components/ui";
import { useFilterOptions, useSearch } from "@/hooks/useApi";
import { sourceLabel, titleCase } from "@/lib/format";

type Filters = {
  source: string;
  sentiment: string;
  theme: string;
  problem: string;
  severity: string;
  rating: string;
  language: string;
  version: string;
  dateFrom: string;
  dateTo: string;
};

const EMPTY: Filters = {
  source: "",
  sentiment: "",
  theme: "",
  problem: "",
  severity: "",
  rating: "",
  language: "",
  version: "",
  dateFrom: "",
  dateTo: "",
};

function Explorer({ slug }: { slug: string }) {
  const sp = useSearchParams();
  const fromParams = (): Filters => ({
    ...EMPTY,
    source: sp.get("source") ?? "",
    sentiment: sp.get("sentiment") ?? "",
    theme: sp.get("theme") ?? "",
    problem: sp.get("problem") ?? "",
  });
  const [filters, setFilters] = useState<Filters>(fromParams);
  const [qInput, setQInput] = useState("");
  const [q, setQ] = useState("");
  const [mode, setMode] = useState("hybrid");
  const [page, setPage] = useState(1);
  const options = useFilterOptions(slug);

  // Links from other pages (a theme, a problem) change the URL while this page is mounted.
  useEffect(() => {
    setFilters({
      ...EMPTY,
      source: sp.get("source") ?? "",
      sentiment: sp.get("sentiment") ?? "",
      theme: sp.get("theme") ?? "",
      problem: sp.get("problem") ?? "",
    });
    setPage(1);
  }, [sp]);

  const update = (key: keyof Filters, value: string) => {
    setFilters((f) => ({ ...f, [key]: value }));
    setPage(1);
  };

  const results = useSearch({
    product: slug,
    q: q || undefined,
    mode: q ? mode : undefined,
    source: filters.source || undefined,
    sentiment: filters.sentiment || undefined,
    theme: filters.theme || undefined,
    problem: filters.problem || undefined,
    severity: filters.severity || undefined,
    rating: filters.rating || undefined,
    language: filters.language || undefined,
    version: filters.version || undefined,
    date_from: filters.dateFrom ? `${filters.dateFrom}T00:00:00Z` : undefined,
    date_to: filters.dateTo ? `${filters.dateTo}T23:59:59Z` : undefined,
    page,
    page_size: 15,
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setQ(qInput.trim());
    setPage(1);
  };

  const clear = () => {
    setFilters(EMPTY);
    setQInput("");
    setQ("");
    setPage(1);
  };

  const opts = options.data;
  const strings = (items: string[] | undefined, label?: (v: string) => string) =>
    (items ?? []).map((v) => ({ value: v, label: label ? label(v) : v }));

  return (
    <>
      <PageHeader
        title="Feedback explorer"
        description="Search by meaning and keywords, and filter by any field. Every review links back to its original source when one exists."
      />

      <Card className="p-4">
        <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
          <label className="flex min-w-[16rem] flex-1 flex-col gap-1 text-xs font-medium text-muted">
            Search
            <input
              value={qInput}
              onChange={(e) => setQInput(e.target.value)}
              placeholder="e.g. slow responses during peak hours"
              className="rounded-md border border-line bg-surface px-3 py-1.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/40"
            />
          </label>
          <FilterSelect
            label="Search mode"
            value={mode}
            onChange={(v) => setMode(v || "hybrid")}
            allLabel="Hybrid"
            options={[
              { value: "keyword", label: "Keyword" },
              { value: "semantic", label: "Semantic" },
            ]}
          />
          <Button type="submit">
            <Search className="h-4 w-4" /> Search
          </Button>
        </form>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <FilterSelect
            label="Source"
            value={filters.source}
            onChange={(v) => update("source", v)}
            options={strings(opts?.sources, sourceLabel)}
          />
          <FilterSelect
            label="Sentiment"
            value={filters.sentiment}
            onChange={(v) => update("sentiment", v)}
            options={["positive", "negative", "neutral", "mixed"].map((v) => ({ value: v, label: titleCase(v) }))}
          />
          <FilterSelect
            label="Rating"
            value={filters.rating}
            onChange={(v) => update("rating", v)}
            options={[5, 4, 3, 2, 1].map((n) => ({ value: String(n), label: `${n} stars` }))}
          />
          <FilterSelect
            label="Severity"
            value={filters.severity}
            onChange={(v) => update("severity", v)}
            options={["critical", "high", "medium", "low"].map((v) => ({ value: v, label: titleCase(v) }))}
          />
          <FilterSelect
            label="Theme"
            value={filters.theme}
            onChange={(v) => update("theme", v)}
            options={strings(opts?.themes, titleCase)}
          />
          <FilterSelect
            label="Problem"
            value={filters.problem}
            onChange={(v) => update("problem", v)}
            options={strings(opts?.problems)}
          />
          <FilterSelect
            label="Language"
            value={filters.language}
            onChange={(v) => update("language", v)}
            options={strings(opts?.languages, (v) => v.toUpperCase())}
          />
          <FilterSelect
            label="Version"
            value={filters.version}
            onChange={(v) => update("version", v)}
            options={strings(opts?.versions)}
          />
          <label className="flex flex-col gap-1 text-xs font-medium text-muted">
            From date
            <input
              type="date"
              value={filters.dateFrom}
              onChange={(e) => update("dateFrom", e.target.value)}
              className="rounded-md border border-line bg-surface px-2 py-1.5 text-sm text-fg"
            />
          </label>
          <label className="flex flex-col gap-1 text-xs font-medium text-muted">
            To date
            <input
              type="date"
              value={filters.dateTo}
              onChange={(e) => update("dateTo", e.target.value)}
              className="rounded-md border border-line bg-surface px-2 py-1.5 text-sm text-fg"
            />
          </label>
          <div className="flex items-end">
            <Button variant="ghost" onClick={clear}>
              Clear all
            </Button>
          </div>
        </div>
      </Card>

      <div className="mt-4">
        {results.isLoading ? (
          <div className="space-y-3">
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
          </div>
        ) : results.error ? (
          <ErrorState error={results.error} onRetry={() => results.refetch()} />
        ) : results.data && results.data.items.length > 0 ? (
          <>
            <p className="mb-3 text-xs text-muted">
              {results.data.meta.total} results · search mode: {results.data.mode}
              {results.data.mode === "hybrid" && " (SQL filters + keyword + semantic)"}
            </p>
            <div className="space-y-3">
              {results.data.items.map((r) => (
                <ReviewCard key={r.id} review={r} />
              ))}
            </div>
            <Pagination meta={results.data.meta} onPage={setPage} />
          </>
        ) : (
          <EmptyState title="No reviews match these filters" hint="Try removing a filter or changing the search text." />
        )}
      </div>
    </>
  );
}

export default function ReviewsPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64" />}>
      <ProductGate>{(slug) => <Explorer slug={slug} />}</ProductGate>
    </Suspense>
  );
}