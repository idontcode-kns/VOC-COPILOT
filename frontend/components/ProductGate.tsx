"use client";

import { Fragment, type ReactNode } from "react";

import { EmptyState, ErrorState, Skeleton } from "@/components/ui";
import { useProduct } from "@/hooks/useProduct";

/** Waits for the product list, then renders children with the active product slug. */
export function ProductGate({ children }: { children: (slug: string) => ReactNode }) {
  const { slug, isLoading, error, refetch } = useProduct();

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-64" />
      </div>
    );
  }
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!slug) {
    return (
      <EmptyState
        title="No products found"
        hint="Seed the database: run python scripts\seed.py from the repository root."
      />
    );
  }
  return <Fragment key={slug}>{children(slug)}</Fragment>;
}