"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { HBars, WeeklyChart } from "@/components/charts";
import { Pagination } from "@/components/Pagination";
import { whyDetected } from "@/components/ProblemPanel";
import { ProductGate } from "@/components/ProductGate";
import { ReviewCard } from "@/components/ReviewCard";
import {
  Badge,
  Card,
  CardHeader,
  EmptyState,
  ErrorState,
  FilterSelect,
  Meter,
  PageHeader,
  SeverityBadge,
  Skeleton,
  StatusBadge,
  strengthTone,
} from "@/components/ui";
import { useAllProblems, useProblemDetail, useProblemExplore, useSearch } from "@/hooks/useApi";
import { formatDate, sourceLabel, titleCase } from "@/lib/format";
import type { ExploreBreakdown, ProblemOut } from "@/types/api";

function summary(p: ProblemOut, explore: ExploreBreakdown | undefined): string {
  const range =
    explore?.first_published && explore.last_published
      ? ` between ${formatDate(explore.first_published)} and ${formatDate(explore.last_published)}`
      : "";
  return `"${p.title}" appears in ${p.frequency} reviews across ${p.source_count} source${p.source_count === 1 ? "" : "s"}${range}.`;
}

function limitations(p: ProblemOut, explore: ExploreBreakdown | undefined): string[] {
  const out: string[] = [];
  if (explore && explore.demo_count > 0) {
    out.push(
      `${explore.demo_count} of ${explore.total} supporting reviews are synthetic demo records, not real customer feedback.`,
    );
  }
  if (p.source_count < 2) {
    out.push("All evidence comes from a single source, so the signal may be specific to that source.");
  }
  if (p.frequency < 10) out.push("Small sample: fewer than 10 supporting reviews.");
  if (p.last_seen && Date.now() - new Date(p.last_seen).getTime() > 60 * 86_400_000) {
    out.push("The most recent supporting review is more than 60 days old.");
  }
  if (p.ai_confidence === null) {
    out.push("This problem label was not produced or reviewed by an LLM, so no AI confidence is recorded.");
  }
  out.push("Counts exclude exact and near-duplicate reviews; duplicates are stored, not deleted.");
  out.push("Sentiment, theme and severity come from rules, demo labels or AI, and are not human-verified.");
  return out;
}

function EvidenceView({ slug }: { slug: string }) {
  const sp = useSearchParams();
  const all = useAllProblems(slug);
  const [override, setOverride] = useState<string | null>(null);
  const [page, setPage] = useState(1);

  const problems = all.data?.problems ?? [];
  const selectedId = override ?? sp.get("problem") ?? problems[0]?.id ?? null;
  const detail = useProblemDetail(selectedId);
  const explore = useProblemExplore(selectedId);
  const p = detail.data;
  const reviews = useSearch(
    { product: slug, problem: p?.title, page, page_size: 6 },
    !!p,
  );

  if (all.isLoading) return <Skeleton className="h-96" />;
  if (all.error) return <ErrorState error={all.error} onRetry={() => all.refetch()} />;
  if (problems.length === 0) {
    return (
      <>
        <PageHeader title="Evidence explorer" />
        <EmptyState
          title="No problems to explain yet"
          hint="Seed the demo data, or ingest real reviews and run python scripts\analyze.py."
        />
      </>
    );
  }

  const realLinks = (reviews.data?.items ?? []).filter((r) => !r.is_demo && r.source_url).length;

  return (
    <>
      <PageHeader
        title="Evidence explorer"
        description="Why should you believe this insight? Every claim below traces back to specific reviews and their sources."
        actions={
          <FilterSelect
            label="Problem"
            value={selectedId ?? ""}
            allLabel="Choose a problem"
            onChange={(v) => {
              setOverride(v || null);
              setPage(1);
            }}
            options={problems.map((x) => ({ value: x.id, label: x.title }))}
          />
        }
      />

      {detail.isLoading && <Skeleton className="h-72" />}
      {detail.error && <ErrorState error={detail.error} onRetry={() => detail.refetch()} />}

      {p && (
        <div className="space-y-6">
          <Card className="p-5">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={p.status} />
              <SeverityBadge severity={p.severity} />
              {p.theme && <Badge>{titleCase(p.theme)}</Badge>}
            </div>
            <h2 className="mt-2 text-lg font-semibold leading-snug">{p.title}</h2>
            <p className="mt-2 text-sm">{summary(p, explore.data)}</p>
            <p className="mt-1 text-xs text-muted">
              Plain-language summary generated from database fields in code, not written by an LLM.
            </p>
          </Card>

          <div className="grid gap-4 md:grid-cols-3">
            <Card className="p-4">
              <p className="text-xs font-medium uppercase tracking-wide text-muted">Evidence strength</p>
              <p className="mt-1 text-3xl font-semibold tabular-nums">{p.evidence_strength.toFixed(2)}</p>
              <div className="mt-2">
                <Meter value={p.evidence_strength} tone={strengthTone(p.evidence_strength)} />
              </div>
              <p className="mt-2 text-xs text-muted">
                How much to trust that this is a real pattern. Based on how many reviews, how many
                independent sources, how recent, how consistent, and over how long a period.
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs font-medium uppercase tracking-wide text-muted">AI confidence</p>
              <p className="mt-1 text-3xl font-semibold tabular-nums">
                {p.ai_confidence === null ? "n/a" : p.ai_confidence.toFixed(2)}
              </p>
              <p className="mt-2 text-xs text-muted">
                How sure a model was when it named this problem. It is a separate number from evidence
                strength: a model can be confident about a problem only one person mentioned.
                {p.ai_confidence === null && " No model named this problem, so none is recorded."}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs font-medium uppercase tracking-wide text-muted">Time range</p>
              <p className="mt-1 text-sm font-medium">
                {formatDate(p.first_seen)} → {formatDate(p.last_seen)}
              </p>
              <p className="mt-2 text-xs text-muted">
                {Math.round(p.recency_score * 100)}% of the reviews are from the last 30 days.
              </p>
              <p className="mt-1 text-xs text-muted">
                {realLinks} of {reviews.data?.items.length ?? 0} reviews on this page link to a real
                original source.
              </p>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader
                title="Source diversity"
                subtitle={`${p.source_count} source${p.source_count === 1 ? "" : "s"} report this`}
              />
              <div className="p-4">
                <HBars
                  tone="mix"
                  items={Object.entries(p.source_breakdown).map(([label, value]) => ({
                    label: sourceLabel(label),
                    value,
                  }))}
                />
              </div>
            </Card>
            <Card>
              <CardHeader title="Trend" subtitle="Reviews per week" />
              <div className="p-3">
                <WeeklyChart weekly={explore.data?.weekly ?? []} />
              </div>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader title="Why it was detected" />
              <ul className="list-disc space-y-1 px-8 py-3 text-sm">
                {whyDetected(p).map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </Card>
            <Card>
              <CardHeader title="Data limitations" subtitle="Automatic data-quality notes" />
              <ul className="list-disc space-y-1 px-8 py-3 text-sm">
                {limitations(p, explore.data).map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </Card>
          </div>

          <div>
            <h3 className="mb-3 text-sm font-semibold">Supporting reviews</h3>
            {reviews.isLoading ? (
              <Skeleton className="h-40" />
            ) : reviews.error ? (
              <ErrorState error={reviews.error} onRetry={() => reviews.refetch()} />
            ) : reviews.data && reviews.data.items.length > 0 ? (
              <>
                <div className="space-y-3">
                  {reviews.data.items.map((r) => (
                    <ReviewCard key={r.id} review={r} />
                  ))}
                </div>
                <Pagination meta={reviews.data.meta} onPage={setPage} />
                <Link
                  href={`/reviews?problem=${encodeURIComponent(p.title)}`}
                  className="mt-3 inline-block text-sm font-medium text-accent hover:underline"
                >
                  Open these in the feedback explorer →
                </Link>
              </>
            ) : (
              <EmptyState title="No supporting reviews found" />
            )}
          </div>
        </div>
      )}
    </>
  );
}

export default function EvidencePage() {
  return (
    <Suspense fallback={<Skeleton className="h-64" />}>
      <ProductGate>{(slug) => <EvidenceView slug={slug} />}</ProductGate>
    </Suspense>
  );
}