"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

import { ProductProvider } from "@/hooks/useProduct";
import { ThemeProvider } from "@/hooks/useTheme";

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { staleTime: 60_000, retry: 1, refetchOnWindowFocus: false },
        },
      }),
  );
  return (
    <QueryClientProvider client={client}>
      <ThemeProvider>
        <ProductProvider>{children}</ProductProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}