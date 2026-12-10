"use client";

import { useQuery } from "@tanstack/react-query";
import { panelGetir } from "./api";

/** Ana sayfa özeti: tarama çalışırken 5 sn'de, yoksa 60 sn'de bir yenilenir. */
export function usePanel() {
  return useQuery({
    queryKey: ["panel"],
    queryFn: panelGetir,
    refetchInterval: (q) => (q.state.data?.aktif_tarama ? 5_000 : 60_000),
  });
}
