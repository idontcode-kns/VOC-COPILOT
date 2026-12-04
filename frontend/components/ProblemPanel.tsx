"use client";

import Link from "next/link";

import { HBars, WeeklyChart } from "@/components/charts";
import { ReviewCard } from "@/components/ReviewCard";
import {
  Badge,
  Card,
  CardHeader,
  EmptyState,
  ErrorState,
  Meter,
  SeverityBadge,
  Skeleton,
  StatusBadge,
  strengthTone,
} from "@/components/ui";
import { useAllEvents, useProblemDetail, useProblemExplore } from "@/hooks/useApi";
import { formatDate, signedPercent, sourceLabel, titleCase } from "@/lib/format";
import type { EventOut, ProblemOut, WeekPoint } from "@/types/api";

export function whyDetected(p: ProblemOut): string[] {
  const lines: string[] = [];
  lines.push(`${p.frequency} distinct reviews describe this problem (duplicates excluded).`);
  lines.push(`It is reported across ${p.source_count} source${p.source_count === 1 ? "" : "s"}.`);
  if (p.growth_rate > 0.25) {
    lines.push(`Mentions grew ${signedPercent(p.growth_rate)} in the last 30 days versus the 30 days before.`);
  } else if (p.growth_rate < -0.25) {
    lines.push(`Mentions fell ${signedPercent(p.growth_rate)} in the last 30 days versus the 30 days before.`);
  } else {
    lines.push("Mention volume is roughly stable between the last two 30-day windows.");
  }
  lines.push(`${Math.round(p.recency_score * 100)}% of its reviews were published in the last 30 days.`);
  if (p.severity) lines.push(`Severity is ${p.severity}, taken from review classification.`);
  lines.push(
    `Evidence strength is ${p.evidence_strength.toFixed(2)}, combining volume, source diversity, recency, sentiment agreement and time span.`,
  );
  return lines;
}

function peakWeek(weekly: WeekPoint[]): WeekPoint | null {
  if (weekly.length === 0) return null;
  return weekly.reduce((best, w) => (w.count > best.count ? w : best), weekly[0]);
}

/** Events within 14 days of the problem's busiest week. Timing only, never causal. */
export function eventsNearPeak(weekly: WeekPoint[], events: EventOut[]): EventOut[] {
  const peak = peakWeek(weekly);
  if (!peak) return [];
  const center = new Date(`${peak.week}T00:00:00`).getTime();
  const window = 14 * 86_400_000;
  return events
    .filter((e) => Math.abs(new Date(e.published_at).getTime() - center) <= window)
    .slice(0, 5);
}

export function ProblemPanel({ problemId, slug }: { problemId: string; slug: string }) {
  const detail = useProblemDetail(problemId);
  const explore = useProblemExplore(problemId);
  const events = useAllEvents(slug);

  if (detail.isLoading) return <Skeleton className="h-96" />;
  if (detail.error) return <ErrorState error={detail.error} onRetry={() => detail.refetch()} />;
  const p = detail.data;
  if (!p) return null;

  const weekly = explore.data?.weekly ?? [];
  const related = eventsNearPeak(weekly, events.data?.items ?? []);
  const peak = peakWeek(weekly);

  return (
    <div className="space-y-4">
      <Card className="p-4">
        <div className="flex flex-wrap gap-2">
          <StatusBadge status={p.status} />
          <SeverityBadge severity={p.severity} />
          {p.theme && <Badge>{titleCase(p.theme)}</Badge>}
        </div>
        <h2 className="mt-2 text-base font-semibold leading-snug">{p.title}</h2>
        {p.description && <p className="mt-1 text-sm text-muted">{p.description}</p>}
        <div className="mt-3">
          <div className="mb-1 flex justify-between text-xs text-muted">
            <span>Evidence strength</span>
            <span className="tabular-nums">{p.evidence_strength.toFixed(2)}</span>
          </div>
          <Meter value={p.evidence_strength} tone={strengthTone(p.evidence_strength)} />
        </div>
        <Link
          href={`/evidence?problem=${p.id}`}
          className="mt-3 inline-block text-sm font-medium text-accent hover:underline"
        >
          Open full evidence view →
        </Link>
      </Card>

      <Card>
        <CardHeader title="Why it was detected" subtitle="Facts from the database, not AI interpretation" />
        <ul className="list-disc space-y-1 px-8 py-3 text-sm">
          {whyDetected(p).map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </Card>

      <Card>
        <CardHeader title="Trend" subtitle="Reviews per week (last 26 weeks)" />
        <div className="p-3">
          <WeeklyChart weekly={weekly} />
        </div>
      </Card>

      <Card>
        <CardHeader title="Sources" />
        <div className="p-4">
          <HBars
            items={Object.entries(p.source_breakdown).map(([label, value]) => ({
              label: sourceLabel(label),
              value,
            }))}
          />
        </div>
      </Card>

      <Card>
        <CardHeader title="Affected themes" />
        <div className="p-4">
          <HBars
            tone="mix"
            items={Object.entries(explore.data?.theme_breakdown ?? {})
              .sort((a, b) => b[1] - a[1])
              .map(([label, value]) => ({
                label: titleCase(label),
                value,
                href: `/reviews?theme=${encodeURIComponent(label)}`,
              }))}
          />
        </div>
      </Card>

      <Card>
        <CardHeader
          title="Product events near the busiest week"
          subtitle={
            peak
              ? `Busiest week started ${formatDate(peak.week)}. Timing only; this does not show cause.`
              : "Not enough data"
          }
        />
        <div className="space-y-2 p-4 text-sm">
          {related.length === 0 ? (
            <EmptyState title="No product events within 14 days of the busiest week" />
          ) : (
            related.map((e) => (
              <div key={e.id} className="flex items-start justify-between gap-3">
                <span>{e.title}</span>
                <span className="shrink-0 text-xs text-muted">{formatDate(e.published_at)}</span>
              </div>
            ))
          )}
        </div>
      </Card>

      <Card>
        <CardHeader title="Supporting evidence" subtitle="Most recent supporting reviews" />
        <div className="space-y-3 p-3">
          {p.sample_evidence.length === 0 ? (
            <EmptyState title="No linked reviews" />
          ) : (
            p.sample_evidence.map((r) => <ReviewCard key={r.id} review={r} compact />)
          )}
        </div>
      </Card>
    </div>
  );
}