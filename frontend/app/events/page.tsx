"use client";

import { useState } from "react";

import { EventComparisonView } from "@/components/EventComparison";
import { Pagination } from "@/components/Pagination";
import { ProductGate } from "@/components/ProductGate";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  FilterSelect,
  PageHeader,
  Segmented,
  Skeleton,
} from "@/components/ui";
import { useEvents } from "@/hooks/useApi";
import { formatDate, isHttpUrl, titleCase } from "@/lib/format";

const EVENT_TYPES = [
  "launch",
  "feature_release",
  "ui_redesign",
  "pricing_change",
  "policy_change",
  "model_update",
  "outage",
  "integration_release",
  "other",
];

function Events({ slug }: { slug: string }) {
  const [type, setType] = useState("");
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<string | null>(null);
  const [windowDays, setWindowDays] = useState(14);
  const events = useEvents({ product: slug, event_type: type || undefined, page, page_size: 8 });

  return (
    <>
      <PageHeader
        title="Product events"
        description="Official launches, changes and outages. These are not customer feedback. Compare the feedback before and after each one; the comparison shows timing, never cause."
        actions={
          <Segmented
            value={windowDays}
            onChange={setWindowDays}
            options={[
              { value: 7, label: "7-day window" },
              { value: 14, label: "14-day window" },
              { value: 30, label: "30-day window" },
            ]}
          />
        }
      />
      <div className="mb-4">
        <FilterSelect
          label="Event type"
          value={type}
          onChange={(v) => {
            setType(v);
            setPage(1);
          }}
          options={EVENT_TYPES.map((v) => ({ value: v, label: titleCase(v) }))}
        />
      </div>

      {events.isLoading ? (
        <Skeleton className="h-64" />
      ) : events.error ? (
        <ErrorState error={events.error} onRetry={() => events.refetch()} />
      ) : events.data && events.data.items.length > 0 ? (
        <>
          <div className="space-y-4">
            {events.data.items.map((e) => (
              <Card key={e.id} className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold">{e.title}</h2>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                      <Badge tone="accent">{titleCase(e.event_type)}</Badge>
                      <span>{formatDate(e.published_at)}</span>
                      {e.source_name && <span>· {e.source_name}</span>}
                      {e.is_demo && <Badge tone="warn">Demo event</Badge>}
                      {!e.is_demo && isHttpUrl(e.source_url) && (
                        <a
                          href={e.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-medium text-accent hover:underline"
                        >
                          Official announcement
                        </a>
                      )}
                    </div>
                    {e.description && <p className="mt-2 text-sm">{e.description}</p>}
                  </div>
                  <Button variant="ghost" onClick={() => setOpen(open === e.id ? null : e.id)}>
                    {open === e.id ? "Hide comparison" : "Compare before / after"}
                  </Button>
                </div>
                {open === e.id && (
                  <div className="mt-4 border-t border-line pt-4">
                    <EventComparisonView eventId={e.id} windowDays={windowDays} />
                  </div>
                )}
              </Card>
            ))}
          </div>
          <Pagination meta={events.data.meta} onPage={setPage} />
        </>
      ) : (
        <EmptyState title="No events found" hint="Product events are loaded by the seed script or added to the database." />
      )}
    </>
  );
}

export default function EventsPage() {
  return <ProductGate>{(slug) => <Events slug={slug} />}</ProductGate>;
}