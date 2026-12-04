"use client";

import Link from "next/link";
import { useState } from "react";

import { HBars, SentimentBar, TrendChart } from "@/components/charts";
import { EventComparisonView } from "@/components/EventComparison";
import { ReviewCard } from "@/components/ReviewCard";
import {
  Badge,
  Card,
  CardHeader,
  DemoBanner,
  EmptyState,
  ErrorState,
  Meter,
  PageHeader,
  Segmented,
  Skeleton,
  Stat,
  StatusBadge,
  strengthTone,
} from "@/components/ui";
import {
  useAllProblems,
  useEvents,
  useOverview,
  useProductDetail,
  useTrends,
} from "@/hooks/useApi";
import {
  formatDate,
  formatNumber,
  percent,
  sentimentPercent,
  signedPercent,
  sourceLabel,
  titleCase,
} from "@/lib/format";

function ProductView({ id }: { id: string }) {
  const [days, setDays] = useState(90);
  const [windowDays, setWindowDays] = useState(14);
  const detail = useProductDetail(id);
  const slug = detail.data?.slug ?? "";
  const overview = useOverview(slug);
  const trends = useTrends(slug, days);
  const problems = useAllProblems(slug);
  const latestEvent = useEvents({ product: slug, page_size: 1 });

  if (detail.isLoading) return <Skeleton className="h-96" />;
  if (detail.error) return <ErrorState error={detail.error} onRetry={() => detail.refetch()} />;
  const p = detail.data;
  if (!p) return null;

  const o = overview.data;
  const topProblems = (problems.data?.problems ?? []).slice(0, 3);
  const event = latestEvent.data?.items[0];

  return (
    <>
      <PageHeader
        title={p.name}
        description={`${p.company}${p.category ? ` · ${p.category}` : ""}${p.description ? ` — ${p.description}` : ""}`}
        actions={
          <Link href="/products" className="text-sm font-medium text-accent hover:underline">
            ← All products
          </Link>
        }
      />
      {p.is_demo && <DemoBanner />}

      <h2 className="mb-2 text-sm font-semibold text-muted">Product health snapshot</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Stat label="Feedback volume" value={formatNumber(p.review_count)} hint="Duplicates excluded" />
        <Stat
          label="Negative share"
          value={percent(sentimentPercent(p.sentiment_breakdown, "negative"))}
        />
        <Stat label="Average rating" value={p.avg_rating ?? "–"} />
        <Stat
          label="30-day growth"
          value={
            o?.feedback_growth_pct === null || o?.feedback_growth_pct === undefined
              ? "–"
              : signedPercent(o.feedback_growth_pct / 100)
          }
        />
        <Stat
          label="Emerging problems"
          value={o?.emerging_problems_count ?? "–"}
          tone={o && o.emerging_problems_count > 0 ? "warn" : "neutral"}
        />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Feedback trend"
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
          <div className="p-3">
            {trends.isLoading ? <Skeleton className="h-64" /> : <TrendChart points={trends.data?.points ?? []} />}
          </div>
        </Card>
        <Card>
          <CardHeader title="Sentiment" />
          <div className="p-4">
            <SentimentBar breakdown={p.sentiment_breakdown} />
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader title="Themes" />
          <div className="p-4">
            <HBars
              items={(o?.top_themes ?? []).map((t) => ({
                label: titleCase(t.theme),
                value: t.count,
                href: `/reviews?theme=${encodeURIComponent(t.theme)}`,
              }))}
            />
          </div>
        </Card>
        <Card>
          <CardHeader title="Sources" />
          <div className="p-4">
            <HBars
              tone="mix"
              items={Object.entries(o?.source_distribution ?? {})
                .sort((a, b) => b[1] - a[1])
                .map(([source, value]) => ({ label: sourceLabel(source), value }))}
            />
          </div>
        </Card>
        <Card>
          <CardHeader title="Top evidence" subtitle="Strongest problem signals" />
          <div className="divide-y divide-line">
            {topProblems.length === 0 ? (
              <div className="p-4">
                <EmptyState title="No problems yet" />
              </div>
            ) : (
              topProblems.map((pr) => (
                <Link
                  key={pr.id}
                  href={`/evidence?problem=${pr.id}`}
                  className="block px-4 py-3 hover:bg-subtle"
                >
                  <p className="text-sm leading-snug">{pr.title}</p>
                  <div className="mt-1.5 flex items-center gap-2">
                    <StatusBadge status={pr.status} />
                    <span className="text-xs text-muted">{pr.frequency} reviews</span>
                  </div>
                  <div className="mt-2">
                    <Meter value={pr.evidence_strength} tone={strengthTone(pr.evidence_strength)} />
                  </div>
                </Link>
              ))
            )}
          </div>
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader
          title="Latest product event: before vs after"
          subtitle="Timing comparison only; it never claims the event caused a change"
          action={
            <Segmented
              value={windowDays}
              onChange={setWindowDays}
              options={[
                { value: 7, label: "7d" },
                { value: 14, label: "14d" },
                { value: 30, label: "30d" },
              ]}
            />
          }
        />
        <div className="p-4">
          {event ? (
            <>
              <div className="mb-3 flex flex-wrap items-center gap-2 text-sm">
                <span className="font-medium">{event.title}</span>
                <Badge>{titleCase(event.event_type)}</Badge>
                <span className="text-xs text-muted">{formatDate(event.published_at)}</span>
                {event.is_demo && <Badge tone="warn">Demo</Badge>}
              </div>
              <EventComparisonView eventId={event.id} windowDays={windowDays} />
            </>
          ) : (
            <EmptyState title="No product events recorded" />
          )}
        </div>
      </Card>

      <Card className="mt-6">
        <CardHeader title="Recent reviews" />
        <div className="space-y-3 p-3">
          {(o?.recent_feedback ?? []).map((r) => (
            <ReviewCard key={r.id} review={r} compact />
          ))}
        </div>
      </Card>
    </>
  );
}

export default function ProductPage({ params }: { params: { id: string } }) {
  return <ProductView id={params.id} />;
}
