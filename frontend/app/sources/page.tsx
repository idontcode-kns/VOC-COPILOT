"use client";

import clsx from "clsx";
import { useState } from "react";

import { HBars, LineTrend, SentimentBar } from "@/components/charts";
import { ProductGate } from "@/components/ProductGate";
import {
  Badge,
  Card,
  CardHeader,
  EmptyState,
  ErrorState,
  PageHeader,
  Segmented,
  Skeleton,
} from "@/components/ui";
import { useSourceDetail, useSourceList, useSourcesAnalytics } from "@/hooks/useApi";
import { formatNumber, signedPercent, sourceLabel, titleCase } from "@/lib/format";

function SourceDetailPanel({ name, slug }: { name: string; slug: string }) {
  const [days, setDays] = useState(90);
  const detail = useSourceDetail(name, slug, days);

  return (
    <Card>
      <CardHeader
        title={`${sourceLabel(name)} detail`}
        subtitle="Themes, problems and trend for this source only"
        action={
          <Segmented
            value={days}
            onChange={setDays}
            options={[
              { value: 30, label: "30d" },
              { value: 90, label: "90d" },
              { value: 180, label: "180d" },
            ]}
          />
        }
      />
      <div className="space-y-5 p-4">
        {detail.isLoading ? (
          <Skeleton className="h-64" />
        ) : detail.error ? (
          <ErrorState error={detail.error} onRetry={() => detail.refetch()} />
        ) : detail.data ? (
          <>
            <p className="text-sm text-muted">
              {formatNumber(detail.data.total)} reviews in the last {detail.data.days} days
            </p>
            <LineTrend points={detail.data.trend} />
            <div className="grid gap-5 md:grid-cols-2">
              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Top themes</h4>
                <HBars
                  items={detail.data.themes.map((t) => ({
                    label: titleCase(t.label),
                    value: t.count,
                    href: `/reviews?source=${name}&theme=${encodeURIComponent(t.label)}`,
                  }))}
                />
              </div>
              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Top problems</h4>
                <HBars
                  tone="warn"
                  items={detail.data.problems.map((t) => ({
                    label: t.label,
                    value: t.count,
                    href: `/reviews?source=${name}&problem=${encodeURIComponent(t.label)}`,
                  }))}
                />
              </div>
            </div>
          </>
        ) : null}
      </div>
    </Card>
  );
}

function Sources({ slug }: { slug: string }) {
  const registry = useSourceList(slug);
  const analytics = useSourcesAnalytics(slug);
  const [selected, setSelected] = useState<string | null>(null);

  if (registry.isLoading || analytics.isLoading) return <Skeleton className="h-96" />;
  if (registry.error) return <ErrorState error={registry.error} onRetry={() => registry.refetch()} />;
  if (analytics.error) return <ErrorState error={analytics.error} onRetry={() => analytics.refetch()} />;

  const stats = new Map((analytics.data?.sources ?? []).map((s) => [s.source, s] as const));
  const sources = registry.data ?? [];
  if (sources.length === 0) return <EmptyState title="No sources registered" hint="Run python scripts\seed.py" />;

  return (
    <>
      <PageHeader
        title="Source intelligence"
        description="Where feedback comes from, how each source differs, and whether its connector is ready. Sources without credentials stay disabled and never break the app."
      />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {sources.map((s) => {
          const st = stats.get(s.name);
          return (
            <button
              key={s.name}
              type="button"
              onClick={() => setSelected(s.name)}
              className={clsx(
                "rounded-lg border bg-surface p-4 text-left transition hover:border-accent",
                selected === s.name ? "border-accent" : "border-line",
              )}
            >
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-base font-semibold">{sourceLabel(s.name)}</h2>
                <Badge tone={s.status === "ready" ? "pos" : "neutral"}>
                  {s.status === "ready" ? "connector ready" : s.status}
                </Badge>
              </div>
              <p className="mt-1 text-xs text-muted">{s.support_level}</p>
              <p className="mt-2 text-2xl font-semibold tabular-nums">
                {formatNumber(st?.total ?? 0)}
                <span className="ml-1 text-xs font-normal text-muted">reviews</span>
              </p>
              {st ? (
                <>
                  <div className="mt-3">
                    <SentimentBar breakdown={st.sentiment_breakdown} />
                  </div>
                  <p className="mt-3 text-xs text-muted">
                    Avg rating {st.avg_rating ?? "–"} · top theme {titleCase(st.top_theme)} · 30-day growth{" "}
                    {st.growth_pct === null ? "–" : signedPercent(st.growth_pct / 100)}
                  </p>
                </>
              ) : (
                <p className="mt-3 text-xs text-muted">
                  {s.status === "ready" ? "No feedback collected yet." : s.message}
                </p>
              )}
            </button>
          );
        })}
      </div>

      <div className="mt-6">
        {selected ? (
          <SourceDetailPanel key={selected} name={selected} slug={slug} />
        ) : (
          <EmptyState title="Select a source" hint="Click a card to see its themes, problems and trend." />
        )}
      </div>
    </>
  );
}

export default function SourcesPage() {
  return <ProductGate>{(slug) => <Sources slug={slug} />}</ProductGate>;
}