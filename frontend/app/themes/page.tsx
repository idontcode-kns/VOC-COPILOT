"use client";

import clsx from "clsx";
import { useMemo, useState } from "react";

import { ProductGate } from "@/components/ProductGate";
import { ThemePanel } from "@/components/ThemePanel";
import { Badge, Card, CardHeader, EmptyState, ErrorState, PageHeader, Skeleton } from "@/components/ui";
import { useThemes, useThemesAnalytics } from "@/hooks/useApi";
import { formatNumber, signedPercent } from "@/lib/format";
import type { ThemeAnalyticsItem } from "@/types/api";

function sentimentLabel(score: number | null): { text: string; tone: "pos" | "neg" | "neutral" } {
  if (score === null) return { text: "n/a", tone: "neutral" };
  if (score >= 0.2) return { text: "positive", tone: "pos" };
  if (score <= -0.2) return { text: "negative", tone: "neg" };
  return { text: "mixed/neutral", tone: "neutral" };
}

function Themes({ slug }: { slug: string }) {
  const themes = useThemes(slug);
  const analytics = useThemesAnalytics(slug);
  const [selected, setSelected] = useState<string | null>(null);

  const growthBySlug = useMemo(() => {
    const map = new Map<string, ThemeAnalyticsItem>();
    for (const item of analytics.data?.themes ?? []) map.set(item.theme, item);
    return map;
  }, [analytics.data]);

  if (themes.isLoading) return <Skeleton className="h-96" />;
  if (themes.error) return <ErrorState error={themes.error} onRetry={() => themes.refetch()} />;

  const list = (themes.data ?? []).filter((t) => t.review_count > 0);
  if (list.length === 0) {
    return (
      <>
        <PageHeader title="Themes" />
        <EmptyState title="No themes with feedback yet" hint="Seed or ingest data first." />
      </>
    );
  }
  const activeId = selected ?? list[0].id;

  return (
    <>
      <PageHeader
        title="Theme explorer"
        description="What customers keep talking about. Click a theme to see its trend, sentiment, sources, related problems and supporting reviews."
      />
      <div className="grid gap-4 lg:grid-cols-[1fr_440px]">
        <Card>
          <CardHeader title="Themes" subtitle="Ordered by number of reviews" />
          <ul className="divide-y divide-line">
            {list.map((t) => {
              const sentiment = sentimentLabel(t.avg_sentiment_score);
              const growth = growthBySlug.get(t.slug)?.growth_pct;
              return (
                <li key={t.id}>
                  <button
                    type="button"
                    onClick={() => setSelected(t.id)}
                    className={clsx(
                      "flex w-full flex-wrap items-center justify-between gap-3 px-4 py-3 text-left hover:bg-subtle",
                      t.id === activeId && "bg-accent/10",
                    )}
                  >
                    <span className="text-sm font-medium">{t.name}</span>
                    <span className="flex flex-wrap items-center gap-2 text-xs text-muted">
                      <span className="tabular-nums">{formatNumber(t.review_count)} reviews</span>
                      <Badge tone={sentiment.tone}>{sentiment.text}</Badge>
                      {growth !== null && growth !== undefined && (
                        <span title="Last 30 days vs the 30 before">{signedPercent(growth / 100)}</span>
                      )}
                      <span>{t.problem_count} problems</span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </Card>
        <ThemePanel key={activeId} themeId={activeId} />
      </div>
    </>
  );
}

export default function ThemesPage() {
  return <ProductGate>{(slug) => <Themes slug={slug} />}</ProductGate>;
}