import clsx from "clsx";
import type { ReactNode } from "react";

import { ApiError } from "@/lib/api";

export type Tone = "neutral" | "pos" | "neg" | "warn" | "mix" | "accent";

const badgeTone: Record<Tone, string> = {
  neutral: "bg-subtle text-muted",
  pos: "bg-pos/15 text-pos",
  neg: "bg-neg/15 text-neg",
  warn: "bg-warn/15 text-warn",
  mix: "bg-mix/15 text-mix",
  accent: "bg-accent/15 text-accent",
};

const textTone: Record<Tone, string> = {
  neutral: "text-fg",
  pos: "text-pos",
  neg: "text-neg",
  warn: "text-warn",
  mix: "text-mix",
  accent: "text-accent",
};

const barTone: Record<Tone, string> = {
  neutral: "bg-muted",
  pos: "bg-pos",
  neg: "bg-neg",
  warn: "bg-warn",
  mix: "bg-mix",
  accent: "bg-accent",
};

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={clsx("rounded-lg border border-line bg-surface", className)}>{children}</div>;
}

export function CardHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-2 border-b border-line px-4 py-3">
      <div>
        <h3 className="text-sm font-semibold">{title}</h3>
        {subtitle && <p className="mt-0.5 text-xs text-muted">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {description && <p className="mt-1 max-w-2xl text-sm text-muted">{description}</p>}
      </div>
      {actions}
    </div>
  );
}

export function Stat({
  label,
  value,
  hint,
  tone = "neutral",
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  tone?: Tone;
}) {
  return (
    <Card className="p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-muted">{label}</p>
      <p className={clsx("mt-1 text-2xl font-semibold tabular-nums", textTone[tone])}>{value}</p>
      {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
    </Card>
  );
}

export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span
      className={clsx(
        "inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium",
        badgeTone[tone],
      )}
    >
      {children}
    </span>
  );
}

export function SentimentBadge({ sentiment }: { sentiment: string | null }) {
  if (!sentiment) return null;
  const tone: Tone =
    sentiment === "positive"
      ? "pos"
      : sentiment === "negative"
        ? "neg"
        : sentiment === "mixed"
          ? "mix"
          : "neutral";
  return <Badge tone={tone}>{sentiment}</Badge>;
}

export function SeverityBadge({ severity }: { severity: string | null }) {
  if (!severity) return null;
  const tone: Tone =
    severity === "critical"
      ? "neg"
      : severity === "high"
        ? "warn"
        : severity === "medium"
          ? "accent"
          : "neutral";
  return <Badge tone={tone}>{severity} severity</Badge>;
}

export function StatusBadge({ status }: { status: string }) {
  const tone: Tone =
    status === "emerging"
      ? "warn"
      : status === "active"
        ? "accent"
        : status === "resolved"
          ? "pos"
          : "neutral";
  return <Badge tone={tone}>{status}</Badge>;
}

export function Meter({ value, tone = "accent" }: { value: number; tone?: Tone }) {
  const width = Math.max(0, Math.min(1, value)) * 100;
  return (
    <div className="h-1.5 w-full rounded-full bg-subtle">
      <div className={clsx("h-1.5 rounded-full", barTone[tone])} style={{ width: `${width}%` }} />
    </div>
  );
}

export function strengthTone(value: number): Tone {
  if (value >= 0.65) return "pos";
  if (value >= 0.4) return "warn";
  return "neg";
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("animate-pulse rounded bg-subtle", className)} />;
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-dashed border-line px-6 py-10 text-center">
      <p className="text-sm font-medium">{title}</p>
      {hint && <p className="mx-auto mt-1 max-w-md text-xs text-muted">{hint}</p>}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  const status = error instanceof ApiError ? error.status : 0;
  const hint =
    status === 503
      ? "The backend is running but its database is not configured. Check DATABASE_URL on the backend."
      : status === 404
        ? "The requested record was not found."
        : "Check that the backend is running and that NEXT_PUBLIC_API_URL points to it.";
  return (
    <div className="rounded-lg border border-neg/40 bg-neg/10 px-4 py-4">
      <p className="text-sm font-medium text-neg">Something went wrong</p>
      <p className="mt-1 text-sm">{error.message}</p>
      <p className="mt-1 text-xs text-muted">{hint}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-3 rounded-md border border-line bg-surface px-3 py-1.5 text-xs font-medium hover:bg-subtle"
        >
          Try again
        </button>
      )}
    </div>
  );
}

export function DemoBanner() {
  return (
    <div className="mb-4 rounded-lg border border-warn/40 bg-warn/10 px-4 py-2 text-xs">
      <span className="font-semibold text-warn">Synthetic demo data.</span>{" "}
      The reviews and events shown here were generated for demonstration and are not real customer
      feedback or real product announcements.
    </div>
  );
}

export function Button({
  children,
  onClick,
  disabled,
  type = "button",
  variant = "primary",
  className,
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  type?: "button" | "submit";
  variant?: "primary" | "ghost";
  className?: string;
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={clsx(
        "inline-flex items-center justify-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50",
        variant === "primary"
          ? "bg-accent text-white hover:opacity-90 dark:text-slate-900"
          : "border border-line bg-surface hover:bg-subtle",
        className,
      )}
    >
      {children}
    </button>
  );
}

export function FilterSelect({
  label,
  value,
  onChange,
  options,
  allLabel = "All",
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
  allLabel?: string;
}) {
  return (
    <label className="flex min-w-[9rem] flex-col gap-1 text-xs font-medium text-muted">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-md border border-line bg-surface px-2 py-1.5 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/40"
      >
        <option value="">{allLabel}</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}

export function Segmented<T extends string | number>({
  value,
  onChange,
  options,
}: {
  value: T;
  onChange: (value: T) => void;
  options: { value: T; label: string }[];
}) {
  return (
    <div className="inline-flex rounded-md border border-line bg-surface p-0.5">
      {options.map((o) => (
        <button
          key={String(o.value)}
          type="button"
          onClick={() => onChange(o.value)}
          className={clsx(
            "rounded px-2.5 py-1 text-xs font-medium",
            o.value === value ? "bg-accent/15 text-accent" : "text-muted hover:text-fg",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}