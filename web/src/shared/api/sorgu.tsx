"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

export function yeniSorguIstemcisi() {
  return new QueryClient({
    defaultOptions: { queries: { staleTime: 30_000, refetchOnWindowFocus: true, retry: 1 } },
  });
}

export function SorguSaglayici({ children }: { children: ReactNode }) {
  const [istemci] = useState(yeniSorguIstemcisi);
  return <QueryClientProvider client={istemci}>{children}</QueryClientProvider>;
}
