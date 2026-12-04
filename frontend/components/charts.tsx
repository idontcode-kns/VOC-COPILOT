"use client";

import Link from "next/link";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";

import { EmptyState, type Tone } from "@/components/ui";
import { useTheme } from "@/hooks/useTheme";
import type { ProblemOut, SourceTrendPoint, TrendPoint, WeekPoint } from "@/types/api";
import clsx from "clsx";

const LIGHT = {
  pos: "#16a34a",
  neg: "#dc2626",
  warn: "#d97706",
  mix: "#9333ea",
  neu: "#94a3b8",
  accent: "#2563eb",
  grid: "#e2e8f0",
  axis: "#64748b",
  surface: "#ffffff",
  fg: "#0f172a",
};

const DARK = {
  pos: "#4ade80",
  neg: "#f87171",
  warn: "#fbbf24",
  mix: "#c084fc",
  neu: "#64748b",
  accent: "#60a5fa",
  grid: "#243044",
  axis: "#94a3b8",
  surface: "#111827",
  fg: "#e2e8f0",
};

export function useChartColors() {
  const { theme } = useTheme();
  return theme === "dark" ? DARK : LIGHT;
}

function shortDate(value: string): string {
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function tooltipStyle(c: typeof LIGHT) {
  return {
    background: c.surface,
    border: `1px solid ${c.grid}`,
    borderRadius: 8,
    color: c.fg,
    fontSize: 12,
  };
}

export function TrendChart({ points }: { points: TrendPoint[] }) {
  const c = useChartColors();
  if (points.length === 0) return <EmptyState title="No feedback in this period" />;
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={points} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
          <CartesianGrid stroke={c.grid} strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fill: c.axis, fontSize: 11 }}
            tickFormatter={shortDate}
            minTickGap={32}
          />
          <YAxis tick={{ fill: c.axis, fontSize: 11 }} allowDecimals={false} />
          <Tooltip contentStyle={tooltipStyle(c)} labelFormatter={shortDate} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Area type="monotone" dataKey="positive" name="Positive" stackId="1" stroke={c.pos} fill={c.pos} fillOpacity={0.5} />
          <Area type="monotone" dataKey="neutral" name="Neutral" stackId="1" stroke={c.neu} fill={c.neu} fillOpacity={0.4} />
          <Area type="monotone" dataKey="mixed" name="Mixed" stackId="1" stroke={c.mix} fill={c.mix} fillOpacity={0.5} />
          <Area type="monotone" dataKey="negative" name="Negative" stackId="1" stroke={c.neg} fill={c.neg} fillOpacity={0.55} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function WeeklyChart({ weekly }: { weekly: WeekPoint[] }) {
  const c = useChartColors();
  if (weekly.length === 0) return <EmptyState title="No weekly data in this window" />;
  return (
    <div className="h-52 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={weekly} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
          <CartesianGrid stroke={c.grid} strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="week" tick={{ fill: c.axis, fontSize: 11 }} tickFormatter={shortDate} minTickGap={24} />
          <YAxis tick={{ fill: c.axis, fontSize: 11 }} allowDecimals={false} />
          <Tooltip contentStyle={tooltipStyle(c)} labelFormatter={(v) => `Week of ${shortDate(String(v))}`} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="count" name="Reviews" fill={c.accent} radius={[2, 2, 0, 0]} />
          <Bar dataKey="negative" name="Negative" fill={c.neg} radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function LineTrend({ points }: { points: SourceTrendPoint[] }) {
  const c = useChartColors();
  if (points.length === 0) return <EmptyState title="No feedback from this source in the period" />;
  return (
    <div className="h-52 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={points} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
          <CartesianGrid stroke={c.grid} strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="date" tick={{ fill: c.axis, fontSize: 11 }} tickFormatter={shortDate} minTickGap={32} />
          <YAxis tick={{ fill: c.axis, fontSize: 11 }} allowDecimals={false} />
          <Tooltip contentStyle={tooltipStyle(c)} labelFormatter={shortDate} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Line type="monotone" dataKey="total" name="Reviews" stroke={c.accent} dot={false} strokeWidth={2} />
          <Line type="monotone" dataKey="negative" name="Negative" stroke={c.neg} dot={false} strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

type RadarDatum = { x: number; y: number; z: number; problem: ProblemOut };

function RadarTooltip({ active, payload }: { active?: boolean; payload?: { payload: RadarDatum }[] }) {
  if (!active || !payload || payload.length === 0) return null;
  const { problem } = payload[0].payload;
  return (
    <div className="max-w-xs rounded-lg border border-line bg-surface p-3 text-xs shadow">
      <p className="font-semibold">{problem.title}</p>
      <p className="mt-1 text-muted">
        {problem.frequency} reviews · {problem.source_count} sources · {problem.severity ?? "n/a"} severity
      </p>
      <p className="text-muted">
        Growth {Math.round(problem.growth_rate * 100)}% · evidence strength{" "}
        {problem.evidence_strength.toFixed(2)}
      </p>
      <p className="mt-1 text-accent">Click to open the evidence</p>
    </div>
  );
}

export function ProblemRadar({
  problems,
  onSelect,
}: {
  problems: ProblemOut[];
  onSelect: (problem: ProblemOut) => void;
}) {
  const c = useChartColors();
  if (problems.length === 0) return <EmptyState title="No problems detected yet" />;
  const colors: Record<string, string> = {
    critical: c.neg,
    high: c.warn,
    medium: c.accent,
    low: c.neu,
  };
  const groups = (["critical", "high", "medium", "low"] as const)
    .map((severity) => ({
      severity,
      data: problems
        .filter((p) => (p.severity ?? "low") === severity)
        .map<RadarDatum>((p) => ({
          x: Math.round(p.growth_rate * 100),
          y: Number(p.evidence_strength.toFixed(3)),
          z: p.frequency,
          problem: p,
        })),
    }))
    .filter((g) => g.data.length > 0);

  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 8, right: 16, left: -8, bottom: 28 }}>
          <CartesianGrid stroke={c.grid} strokeDasharray="3 3" />
          <XAxis
            type="number"
            dataKey="x"
            name="Growth"
            unit="%"
            tick={{ fill: c.axis, fontSize: 11 }}
            label={{
              value: "Growth: last 30 days vs the 30 before",
              position: "insideBottom",
              offset: -16,
              fill: c.axis,
              fontSize: 11,
            }}
          />
          <YAxis
            type="number"
            dataKey="y"
            name="Evidence strength"
            domain={[0, 1]}
            tick={{ fill: c.axis, fontSize: 11 }}
            label={{
              value: "Evidence strength",
              angle: -90,
              position: "insideLeft",
              offset: 18,
              fill: c.axis,
              fontSize: 11,
            }}
          />
          <ZAxis type="number" dataKey="z" range={[60, 420]} name="Reviews" />
          <Tooltip content={<RadarTooltip />} cursor={{ strokeDasharray: "3 3" }} />
          <Legend wrapperStyle={{ fontSize: 12, bottom: 0 }} />
          {groups.map((g) => (
            <Scatter
              key={g.severity}
              name={`${g.severity} severity`}
              data={g.data}
              fill={colors[g.severity]}
              fillOpacity={0.7}
              onClick={(d: unknown) => {
                const datum = (d as { payload?: RadarDatum }).payload;
                if (datum) onSelect(datum.problem);
              }}
              cursor="pointer"
            />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}

const barClass: Record<Tone, string> = {
  neutral: "bg-muted",
  pos: "bg-pos",
  neg: "bg-neg",
  warn: "bg-warn",
  mix: "bg-mix",
  accent: "bg-accent",
};

export function HBars({
  items,
  tone = "accent",
}: {
  items: { label: string; value: number; href?: string }[];
  tone?: Tone;
}) {
  if (items.length === 0) return <EmptyState title="Nothing to show yet" />;
  const max = Math.max(...items.map((i) => i.value), 1);
  return (
    <ul className="space-y-2.5">
      {items.map((item) => {
        const label = item.href ? (
          <Link href={item.href} className="truncate hover:text-accent hover:underline">
            {item.label}
          </Link>
        ) : (
          <span className="truncate">{item.label}</span>
        );
        return (
          <li key={item.label} className="text-sm">
            <div className="mb-1 flex items-center justify-between gap-3">
              {label}
              <span className="tabular-nums text-muted">{item.value}</span>
            </div>
            <div className="h-1.5 rounded-full bg-subtle">
              <div
                className={clsx("h-1.5 rounded-full", barClass[tone])}
                style={{ width: `${(item.value / max) * 100}%` }}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}

const SENTIMENT_ORDER: { key: string; label: string; cls: string }[] = [
  { key: "positive", label: "Positive", cls: "bg-pos" },
  { key: "neutral", label: "Neutral", cls: "bg-muted/50" },
  { key: "mixed", label: "Mixed", cls: "bg-mix" },
  { key: "negative", label: "Negative", cls: "bg-neg" },
];

export function SentimentBar({ breakdown }: { breakdown: Record<string, number> }) {
  const total = SENTIMENT_ORDER.reduce((sum, s) => sum + (breakdown[s.key] ?? 0), 0);
  if (total === 0) return <EmptyState title="No sentiment data yet" />;
  return (
    <div>
      <div className="flex h-3 overflow-hidden rounded-full bg-subtle">
        {SENTIMENT_ORDER.map((s) => {
          const value = breakdown[s.key] ?? 0;
          if (!value) return null;
          return (
            <div
              key={s.key}
              className={s.cls}
              style={{ width: `${(value / total) * 100}%` }}
              title={`${s.label}: ${value}`}
            />
          );
        })}
      </div>
      <ul className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
        {SENTIMENT_ORDER.map((s) => {
          const value = breakdown[s.key] ?? 0;
          return (
            <li key={s.key} className="flex items-center justify-between gap-2">
              <span className="flex items-center gap-1.5">
                <span className={clsx("inline-block h-2 w-2 rounded-full", s.cls)} />
                {s.label}
              </span>
              <span className="tabular-nums text-muted">
                {value} ({((value / total) * 100).toFixed(0)}%)
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}