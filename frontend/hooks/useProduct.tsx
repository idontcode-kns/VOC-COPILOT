"use client";

import { useQuery } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { api } from "@/lib/api";
import type { ProductOut } from "@/types/api";

const STORAGE_KEY = "pulse.product";

type ProductContextValue = {
  products: ProductOut[];
  product: ProductOut | null;
  slug: string | null;
  setSlug: (slug: string) => void;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
};

const ProductContext = createContext<ProductContextValue | null>(null);

export function ProductProvider({ children }: { children: ReactNode }) {
  const query = useQuery({ queryKey: ["products"], queryFn: api.products });
  const [stored, setStored] = useState<string | null>(null);
  const { refetch } = query;

  useEffect(() => {
    try {
      setStored(window.localStorage.getItem(STORAGE_KEY));
    } catch {
      // storage unavailable; fall back to the default product
    }
  }, []);

  const setSlug = useCallback((value: string) => {
    setStored(value);
    try {
      window.localStorage.setItem(STORAGE_KEY, value);
    } catch {
      // ignore
    }
  }, []);

  const value = useMemo<ProductContextValue>(() => {
    const products = query.data ?? [];
    const product =
      products.find((p) => p.slug === stored) ??
      products.find((p) => p.is_default) ??
      products[0] ??
      null;
    return {
      products,
      product,
      slug: product?.slug ?? null,
      setSlug,
      isLoading: query.isLoading,
      error: query.error,
      refetch: () => {
        void refetch();
      },
    };
  }, [query.data, query.isLoading, query.error, refetch, stored, setSlug]);

  return <ProductContext.Provider value={value}>{children}</ProductContext.Provider>;
}

export function useProduct(): ProductContextValue {
  const ctx = useContext(ProductContext);
  if (!ctx) throw new Error("useProduct must be used inside ProductProvider");
  return ctx;
}