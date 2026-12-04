"use client";

import { Card, CardHeader, EmptyState, ErrorState, Skeleton } from "@/components/ui";
import { useEventComparison } from "@/hooks/useApi";
import { formatDate, titleCase } from "@/lib/format";
import type { ChangeItem, PeriodStats } from "@/types/api";

function PeriodCard({ title, stats }: { title: string; stats: PeriodStats }) {
  return (
    <Card className="p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-muted">{title}</p>
      <p className="mt-1 text-xs text-muted">
        {formatDate(stats.start)} to {formatDate(stats.end)} ({stats.days} days)
      </p>
      <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
        <div>
          <dt className="text-xs text-muted">Reviews</dt>
          <dd className="text-lg font-semibold tabular-nums">{stats.count}</dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Per day</dt>
          <dd className="text-lg font-semibold tabular-nums">{stats.per_day}</dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Negative</dt>
          <dd className="font-medium tabular-nums">{stats.negative_pct}%</dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Avg rating</dt>
          <dd className="font-medium tabular-nums">{stats.avg_rating ?? "–"}</dd>
        </div>
      </dl>
    </Card>
  );
}

function ChangeList({ title, items, format }: { title: string; items: ChangeItem[]; format: boolean }) {
  return (
    <Card>
      <CardHeader title={title} subtitle="Largest changes in review count" />
      <div className="p-4">
        {items.length === 0 ? (
          <EmptyState title="No change in this window" />
        ) : (
          <ul className="space-y-2 text-sm">
            {items.map((item) => (
              <li key={item.label} className="flex items-start justify-between gap-3">
                <span>{format ? titleCase(item.label) : item.label}</span>
                <span className="shrink-0 tabular-nums text-muted">
                  {item.before} → {item.after}{" "}
                  <span className={item.delta > 0 ? "text-warn" : "text-pos"}>
                    ({item.delta > 0 ? "+" : ""}
                    {item.delta})
                  </span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  );
}

export function EventComparisonView({ eventId, windowDays }: { eventId: string; windowDays: number }) {
  const query = useEventComparison(eventId, windowDays);

  if (query.isLoading) return <Skeleton className="h-48" />;
  if (query.error) return <ErrorState error={query.error} onRetry={() => query.refetch()} />;
  const data = query.data;
  if (!data) return null;

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-line bg-subtle px-4 py-3 text-sm">
        {data.statement}
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <PeriodCard title="Before the event" stats={data.before} />
        <PeriodCard title="After the event" stats={data.after} />
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <ChangeList title="Theme changes" items={data.theme_changes} format />
        <ChangeList title="Problem changes" items={data.problem_changes} format={false} />
      </div>
    </div>
  );
}