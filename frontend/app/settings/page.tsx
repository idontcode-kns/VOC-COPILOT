"use client";

import { Moon, Sun } from "lucide-react";

import { ProductGate } from "@/components/ProductGate";
import { Badge, Button, Card, CardHeader, ErrorState, PageHeader, Skeleton } from "@/components/ui";
import { useHealth, useSourceList } from "@/hooks/useApi";
import { useTheme } from "@/hooks/useTheme";
import { API_URL } from "@/lib/api";
import { formatNumber, sourceLabel } from "@/lib/format";

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4 px-4 py-2.5 text-sm">
      <span className="text-muted">{label}</span>
      <span className="text-right font-medium">{value}</span>
    </div>
  );
}

function yesNo(value: boolean, yes = "Yes", no = "No") {
  return <Badge tone={value ? "pos" : "warn"}>{value ? yes : no}</Badge>;
}

function Connectors({ slug }: { slug: string }) {
  const sources = useSourceList(slug);
  if (sources.isLoading) return <Skeleton className="h-40" />;
  if (sources.error) return <ErrorState error={sources.error} onRetry={() => sources.refetch()} />;
  return (
    <div className="divide-y divide-line">
      {(sources.data ?? []).map((s) => (
        <div key={s.name} className="px-4 py-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-medium">{sourceLabel(s.name)}</span>
            <span className="flex items-center gap-2">
              <Badge>{s.support_level}</Badge>
              <Badge tone={s.status === "ready" ? "pos" : "neutral"}>{s.status}</Badge>
            </span>
          </div>
          <p className="mt-1 text-xs text-muted">{s.message}</p>
          {s.configuration_required.length > 0 && (
            <p className="mt-1 text-xs text-muted">
              Needs: <code>{s.configuration_required.join(", ")}</code> in the backend environment
            </p>
          )}
          <p className="mt-1 text-xs text-muted">{formatNumber(s.review_count)} reviews stored</p>
        </div>
      ))}
    </div>
  );
}

export default function SettingsPage() {
  const { theme, toggle } = useTheme();
  const health = useHealth();

  return (
    <>
      <PageHeader
        title="Settings"
        description="Appearance, backend connection status, and data connectors. Secrets are configured on the backend and are never shown here."
      />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader title="Appearance" />
          <div className="p-4">
            <Button variant="ghost" onClick={toggle}>
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              Switch to {theme === "dark" ? "light" : "dark"} mode
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader title="Backend connection" />
          <div className="divide-y divide-line">
            <Row label="API URL" value={API_URL || "not set (NEXT_PUBLIC_API_URL)"} />
            {health.isLoading ? (
              <div className="p-4">
                <Skeleton className="h-24" />
              </div>
            ) : health.error ? (
              <div className="p-4">
                <ErrorState error={health.error} onRetry={() => health.refetch()} />
              </div>
            ) : health.data ? (
              <>
                <Row label="Status" value={yesNo(health.data.status === "ok", "ok", health.data.status)} />
                <Row label="Version" value={health.data.version} />
                <Row label="Environment" value={health.data.environment} />
                <Row label="Database connected" value={yesNo(health.data.database.connected)} />
                <Row label="pgvector enabled" value={yesNo(health.data.database.pgvector)} />
                <Row
                  label="Tables"
                  value={`${health.data.database.tables_present} / ${health.data.database.tables_expected}`}
                />
                <Row label="Embedding model" value={health.data.features.embedding_model} />
                <Row
                  label="Gemini configured"
                  value={yesNo(health.data.features.gemini_configured, "Yes", "No (copilot uses database readout)")}
                />
              </>
            ) : null}
          </div>
        </Card>
      </div>

      <Card className="mt-4">
        <CardHeader
          title="Data connectors"
          subtitle="Connectors without credentials stay disabled. The dashboard keeps working with the demo and local data."
        />
        <ProductGate>{(slug) => <Connectors slug={slug} />}</ProductGate>
      </Card>

      <Card className="mt-4 p-4 text-sm">
        <p className="font-medium">Security notes</p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-muted">
          <li>The frontend holds no secrets: only the public API URL is configured here.</li>
          <li>The database connection string and API keys live only in the backend environment.</li>
          <li>Demo records are labeled as synthetic everywhere they appear.</li>
        </ul>
      </Card>
    </>
  );
}