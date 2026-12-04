"use client";

import Link from "next/link";

import { Badge, Card, EmptyState, ErrorState, PageHeader } from "@/components/ui";
import { useProduct } from "@/hooks/useProduct";
import { formatDate } from "@/lib/format";

export default function ProductsPage() {
  const { products, isLoading, error, refetch } = useProduct();

  return (
    <>
      <PageHeader
        title="Products"
        description="Every product has its own feedback, themes, problems and events. Pick one to see its health and evidence."
      />
      {error ? (
        <ErrorState error={error} onRetry={refetch} />
      ) : isLoading ? (
        <p className="text-sm text-muted">Loading products…</p>
      ) : products.length === 0 ? (
        <EmptyState title="No products found" hint="Seed the database: python scripts\seed.py" />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {products.map((p) => (
            <Link key={p.id} href={`/products/${p.slug}`}>
              <Card className="h-full p-4 transition hover:border-accent">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold">{p.name}</h2>
                  {p.is_default && <Badge tone="accent">Default</Badge>}
                  {p.is_demo && <Badge tone="warn">Demo data</Badge>}
                </div>
                <p className="mt-1 text-xs text-muted">
                  {p.company}
                  {p.category ? ` · ${p.category}` : ""}
                </p>
                {p.description && <p className="mt-2 text-sm">{p.description}</p>}
                <p className="mt-3 text-xs text-muted">Added {formatDate(p.created_at)}</p>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </>
  );
}