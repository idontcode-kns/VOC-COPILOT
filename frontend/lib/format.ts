const ACRONYMS: Record<string, string> = {
  ux: "UX",
  ui: "UI",
  ai: "AI",
  api: "API",
  ios: "iOS",
  vs: "VS",
};

const SOURCE_LABELS: Record<string, string> = {
  google_play: "Google Play",
  youtube: "YouTube",
  reddit: "Reddit",
  github: "GitHub",
  web: "Web",
  local_import: "Local import",
};

export function titleCase(value: string | null | undefined): string {
  if (!value) return "–";
  return value
    .replace(/[-_]+/g, " ")
    .split(" ")
    .filter(Boolean)
    .map((word) => ACRONYMS[word.toLowerCase()] ?? word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function sourceLabel(source: string): string {
  return SOURCE_LABELS[source] ?? titleCase(source);
}

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return "–";
  return new Intl.NumberFormat("en-US").format(value);
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "–";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "–";
  return date.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
}

export function relativeTime(iso: string | null | undefined): string {
  if (!iso) return "–";
  const diff = Date.now() - new Date(iso).getTime();
  if (Number.isNaN(diff)) return "–";
  const days = Math.floor(diff / 86_400_000);
  if (days < 1) return "today";
  if (days < 30) return `${days}d ago`;
  if (days < 365) return `${Math.floor(days / 30)}mo ago`;
  return `${Math.floor(days / 365)}y ago`;
}

/** 0.5 -> "+50%". Input is a fraction. */
export function signedPercent(fraction: number | null | undefined, digits = 0): string {
  if (fraction === null || fraction === undefined || Number.isNaN(fraction)) return "–";
  const text = (fraction * 100).toFixed(digits);
  return `${fraction >= 0 ? "+" : ""}${text}%`;
}

/** 42.3 -> "42%". Input is already a percentage. */
export function percent(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return `${value.toFixed(digits)}%`;
}

export function isHttpUrl(value: string | null | undefined): value is string {
  return !!value && /^https?:\/\//i.test(value);
}

export function sentimentPercent(breakdown: Record<string, number>, key: string): number {
  const total = Object.values(breakdown).reduce((sum, n) => sum + n, 0);
  return total ? ((breakdown[key] ?? 0) / total) * 100 : 0;
}