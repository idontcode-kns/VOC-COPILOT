"use client";

import Link from "next/link";

import { HBars, SentimentBar, WeeklyChart } from "@/components/charts";
import { ReviewCard } from "@/components/ReviewCard";
import {
  Card,
  CardHeader,
  EmptyState,
  ErrorState,
  Meter,
  Skeleton,
  StatusBadge,
  strengthTone,
} from "@/components/ui";
import { useThemeDetail, useThemeExplore } from "@/hooks/useApi";
import { formatNumber, sourceLabel } from "@/lib/format";

export function ThemePanel({ themeId }: { themeId: string }) {
  const detail = useThemeDetail(themeId);
  const explore = useThemeExplore(themeId);

  if (detail.isLoading) return <Skeleton className="h-96" />;
  if (detail.error) return <ErrorState error={detail.error} onRetry={() => detail.refetch()} />;
  const t = detail.data;
  if (!t) return null;

  const sources = Object.entries(explore.data?.source_breakdown ?? {}).sort((a, b) => b[1] - a[1]);

  return (
    <div className="space-y-4">
      <Card className="p-4">
        <h2 className="text-base font-semibold">{t.name}</h2>
        {t.is_ai_generated && <p className="mt-1 text-xs text-muted">Theme created by AI clustering</p>}
        <p className="mt-1 text-sm text-muted">
          {formatNumber(t.review_count)} reviews · {t.problem_count} related problems ·{" "}
          {sources.length} source{sources.length === 1 ? "" : "s"}
        </p>
        <Link
          href={`/reviews?theme=${encodeURIComponent(t.slug)}`}
          className="mt-3 inline-block text-sm font-medium text-accent hover:underline"
        >
          Open all reviews for this theme →
        </Link>
      </Card>

      <Card>
        <CardHeader title="Trend" subtitle="Reviews per week (last 26 weeks)" />
        <div className="p-3">
          <WeeklyChart weekly={explore.data?.weekly ?? []} />
        </div>
      </Card>

      <Card>
        <CardHeader title="Sentiment" />
        <div className="p-4">
          <SentimentBar breakdown={explore.data?.sentiment_breakdown ?? {}} />
        </div>
      </Card>

      <Card>
        <CardHeader title="Source diversity" />
        <div className="p-4">
          <HBars items={sources.map(([label, value]) => ({ label: sourceLabel(label), value }))} />
        </div>
      </Card>

      <Card>
        <CardHeader title="Related problems" subtitle="Click one to open its evidence" />
        <div className="divide-y divide-line">
          {t.related_problems.length === 0 ? (
            <div className="p-4">
              <EmptyState title="No problems linked to this theme" />
            </div>
          ) : (
            t.related_problems.map((p) => (
              <Link
                key={p.id}
                href={`/evidence?problem=${p.id}`}
                className="block px-4 py-3 hover:bg-subtle"
              >
                <div className="flex items-start justify-between gap-3">
                  <span className="text-sm">{p.title}</span>
                  <StatusBadge status={p.status} />
                </div>
                <div className="mt-2">
                  <Meter value={p.evidence_strength} tone={strengthTone(p.evidence_strength)} />
                </div>
              </Link>
            ))
          )}
        </div>
      </Card>

      <Card>
        <CardHeader title="Supporting reviews" subtitle="Most recent reviews in this theme" />
        <div className="space-y-3 p-3">
          {t.sample_reviews.length === 0 ? (
            <EmptyState title="No reviews yet" />
          ) : (
            t.sample_reviews.map((r) => <ReviewCard key={r.id} review={r} compact />)
          )}
        </div>
      </Card>
    </div>
  );
}