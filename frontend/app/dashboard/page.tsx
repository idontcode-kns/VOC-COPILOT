"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { HBars, ProblemRadar, SentimentBar, TrendChart } from "@/components/charts";
import { ProductGate } from "@/components/ProductGate";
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
  SeverityBadge,
  Skeleton,
  Stat,
  StatusBadge,
  strengthTone,
} from "@/components/ui";
import { useAllProblems, useOverview, useTrends } from "@/hooks/useApi";
import { useProduct } from "@/hooks/useProduct";
import {
  formatDate,
  formatNumber,
  percent,
  sentimentPercent,
  signedPercent,
  sourceLabel,
  titleCase,
} from "@/lib/format";

function Dashboard({ slug }: { slug: string }) {
  const router = useRouter();
  const { product } = useProduct();
  const [days, setDays] = useState(90);
  const overview = useOverview(slug);
  const trends = useTrends(slug, days);
  const problems = useAllProblems(slug);

  if (overview.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-72" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }
  if (overview.error) return <ErrorState error={overview.error} onRetry={() => overview.refetch()} />;
  const o = overview.data;
  if (!o) return null;

  const allProblems = problems.data?.problems ?? [];
  const topProblems = allProblems.slice(0, 5);
  const negativePct = sentimentPercent(o.sentiment_breakdown, "negative");
  const growth = o.feedback_growth_pct;

  if (o.total_feedback === 0) {
    return (
      <>
        <PageHeader title="Dashboard" />
        <EmptyState
          title="No feedback yet"
          hint="Seed the demo data (python scripts\seed.py) or ingest a source (python scripts\ingest.py --source local)."
        />
      </>
    );
  }

  return (
    <>
      <PageHeader
        title="Dashboard"
        description={`What are customers experiencing with ${product?.name ?? "this product"}, which problems are growing, and what is the evidence?`}
      />
      {product?.is_demo && <DemoBanner />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <Stat label="Total feedback" value={formatNumber(o.total_feedback)} hint="Duplicates excluded" />
        <Stat
          label="Feedback growth"
          value={growth === null ? "–" : signedPercent(growth / 100)}
          hint="Last 30 days vs the 30 before"
        />
        <Stat
          label="Negative share"
          value={percent(negativePct)}
          tone={negativePct > 40 ? "neg" : "neutral"}
        />
        <Stat label="Average rating" value={o.avg_rating ?? "–"} hint="Out of 5" />
        <Stat
          label="Emerging problems"
          value={o.emerging_problems_count}
          tone={o.emerging_problems_count > 0 ? "warn" : "neutral"}
        />
        <Stat
          label="Top evidence strength"
          value={topProblems[0] ? topProblems[0].evidence_strength.toFixed(2) : "–"}
          hint="Strongest problem signal"
        />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Feedback trend"
            subtitle="Daily reviews by sentiment"
            action={
              <Segmented
                value={days}
                onChange={setDays}
                options={[
                  { value: 30, label: "30d" },
                  { value: 90, label: "90d" },
                  { value: 180, label: "180d" },
                  { value: 540, label: "All" },
                ]}
              />
            }
          />
          <div className="p-3">
            {trends.isLoading ? (
              <Skeleton className="h-64" />
            ) : trends.error ? (
              <ErrorState error={trends.error} onRetry={() => trends.refetch()} />
            ) : (
              <TrendChart points={trends.data?.points ?? []} />
            )}
          </div>
        </Card>
        <Card>
          <CardHeader title="Sentiment mix" />
          <div className="p-4">
            <SentimentBar breakdown={o.sentiment_breakdown} />
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Problem radar"
            subtitle="Each dot is a problem: higher means stronger evidence, further right means growing faster. Click one to open its evidence."
          />
          <div className="p-3">
            {problems.isLoading ? (
              <Skeleton className="h-80" />
            ) : problems.error ? (
              <ErrorState error={problems.error} onRetry={() => problems.refetch()} />
            ) : (
              <ProblemRadar
                problems={allProblems}
                onSelect={(p) => router.push(`/evidence?problem=${p.id}`)}
              />
            )}
          </div>
        </Card>
        <Card>
          <CardHeader title="Top problems" subtitle="Ranked by evidence strength, not raw count" />
          <div className="divide-y divide-line">
            {topProblems.length === 0 ? (
              <div className="p-4">
                <EmptyState title="No problems yet" />
              </div>
            ) : (
              topProblems.map((p) => (
                <Link
                  key={p.id}
                  href={`/evidence?problem=${p.id}`}
                  className="block px-4 py-3 hover:bg-subtle"
                >
                  <p className="text-sm leading-snug">{p.title}</p>
                  <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                    <StatusBadge status={p.status} />
                    <SeverityBadge severity={p.severity} />
                    <span className="text-xs text-muted">
                      {p.frequency} reviews · {signedPercent(p.growth_rate)}
                    </span>
                  </div>
                  <div className="mt-2">
                    <Meter value={p.evidence_strength} tone={strengthTone(p.evidence_strength)} />
                  </div>
                </Link>
              ))
            )}
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Top themes" subtitle="Click a theme to read its reviews" />
          <div className="p-4">
            <HBars
              items={o.top_themes.map((t) => ({
                label: titleCase(t.theme),
                value: t.count,
                href: `/reviews?theme=${encodeURIComponent(t.theme)}`,
              }))}
            />
          </div>
        </Card>
        <Card>
          <CardHeader title="Source distribution" />
          <div className="p-4">
            <HBars
              tone="mix"
              items={Object.entries(o.source_distribution)
                .sort((a, b) => b[1] - a[1])
                .map(([source, value]) => ({
                  label: sourceLabel(source),
                  value,
                  href: "/sources",
                }))}
            />
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Recent feedback" />
          <div className="space-y-3 p-3">
            {o.recent_feedback.map((r) => (
              <ReviewCard key={r.id} review={r} compact />
            ))}
          </div>
        </Card>
        <Card>
          <CardHeader
            title="Recent product events"
            subtitle="Official changes, not customer feedback"
            action={
              <Link href="/events" className="text-xs font-medium text-accent hover:underline">
                Compare before/after →
              </Link>
            }
          />
          <div className="divide-y divide-line">
            {o.recent_events.length === 0 ? (
              <div className="p-4">
                <EmptyState title="No events recorded" />
              </div>
            ) : (
              o.recent_events.map((e) => (
                <div key={e.id} className="px-4 py-3">
                  <p className="text-sm">{e.title}</p>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                    <Badge>{titleCase(e.event_type)}</Badge>
                    <span>{formatDate(e.published_at)}</span>
                    {e.is_demo && <Badge tone="warn">Demo</Badge>}
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </>
  );
}

export default function DashboardPage() {
  return <ProductGate>{(slug) => <Dashboard slug={slug} />}</ProductGate>;
}