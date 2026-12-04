"use client";

import clsx from "clsx";
import { useState } from "react";

import { ProblemRadar } from "@/components/charts";
import { Pagination } from "@/components/Pagination";
import { ProblemPanel } from "@/components/ProblemPanel";
import { ProductGate } from "@/components/ProductGate";
import {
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
import { useAllProblems, useProblems } from "@/hooks/useApi";
import { signedPercent, titleCase } from "@/lib/format";

function Problems({ slug }: { slug: string }) {
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("");
  const [theme, setTheme] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string | null>(null);

  const all = useAllProblems(slug);
  const list = useProblems({
    product: slug,
    severity: severity || undefined,
    status: status || undefined,
    theme: theme || undefined,
    page,
    page_size: 10,
  });

  const themes = Array.from(new Set((all.data?.problems ?? []).map((p) => p.theme).filter(Boolean))) as string[];
  const reset = <T,>(setter: (v: T) => void) => (value: T) => {
    setter(value);
    setPage(1);
  };

  return (
    <>
      <PageHeader
        title="Problem radar"
        description="Problems are ranked by evidence strength, which weighs volume, source diversity, recency, agreement and time span, rather than raw mention count."
      />

      <Card>
        <CardHeader
          title="Radar"
          subtitle="Higher = stronger evidence. Further right = growing faster. Bigger = more reviews. Click a dot to inspect it."
        />
        <div className="p-3">
          {all.isLoading ? (
            <Skeleton className="h-80" />
          ) : all.error ? (
            <ErrorState error={all.error} onRetry={() => all.refetch()} />
          ) : (
            <ProblemRadar problems={all.data?.problems ?? []} onSelect={(p) => setSelected(p.id)} />
          )}
        </div>
      </Card>

      <div className="mt-6 grid gap-4 lg:grid-cols-[1fr_440px]">
        <div>
          <div className="mb-3 flex flex-wrap gap-3">
            <FilterSelect
              label="Severity"
              value={severity}
              onChange={reset(setSeverity)}
              options={["critical", "high", "medium", "low"].map((v) => ({ value: v, label: titleCase(v) }))}
            />
            <FilterSelect
              label="Status"
              value={status}
              onChange={reset(setStatus)}
              options={["emerging", "active", "monitoring", "resolved"].map((v) => ({ value: v, label: titleCase(v) }))}
            />
            <FilterSelect
              label="Theme"
              value={theme}
              onChange={reset(setTheme)}
              options={themes.map((v) => ({ value: v, label: titleCase(v) }))}
            />
          </div>

          <Card>
            {list.isLoading ? (
              <Skeleton className="h-72" />
            ) : list.error ? (
              <ErrorState error={list.error} onRetry={() => list.refetch()} />
            ) : list.data && list.data.items.length > 0 ? (
              <ul className="divide-y divide-line">
                {list.data.items.map((p) => (
                  <li key={p.id}>
                    <button
                      type="button"
                      onClick={() => setSelected(p.id)}
                      className={clsx(
                        "block w-full px-4 py-3 text-left hover:bg-subtle",
                        p.id === selected && "bg-accent/10",
                      )}
                    >
                      <p className="text-sm font-medium leading-snug">{p.title}</p>
                      <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-muted">
                        <StatusBadge status={p.status} />
                        <SeverityBadge severity={p.severity} />
                        <span>{titleCase(p.theme)}</span>
                        <span>{p.frequency} reviews</span>
                        <span>{p.source_count} sources</span>
                        <span>{signedPercent(p.growth_rate)} growth</span>
                        <span>{Math.round(p.recency_score * 100)}% recent</span>
                      </div>
                      <div className="mt-2 flex items-center gap-2">
                        <div className="flex-1">
                          <Meter value={p.evidence_strength} tone={strengthTone(p.evidence_strength)} />
                        </div>
                        <span className="text-xs tabular-nums text-muted">
                          {p.evidence_strength.toFixed(2)}
                        </span>
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="p-4">
                <EmptyState title="No problems match these filters" />
              </div>
            )}
          </Card>
          {list.data && <Pagination meta={list.data.meta} onPage={setPage} />}
        </div>

        <div>
          {selected ? (
            <ProblemPanel key={selected} problemId={selected} slug={slug} />
          ) : (
            <EmptyState
              title="Select a problem"
              hint="Click a dot on the radar or a row in the list to see why it was detected and the evidence behind it."
            />
          )}
        </div>
      </div>
    </>
  );
}

export default function ProblemsPage() {
  return <ProductGate>{(slug) => <Problems slug={slug} />}</ProductGate>;
}