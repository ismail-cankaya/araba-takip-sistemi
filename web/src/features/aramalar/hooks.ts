"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as a from "./api";
import type { AramaGirdi, Filtreler } from "./types";

export const ARAMA_ANAHTARI = ["aramalar"] as const;

export const useAramalar = () => useQuery({ queryKey: ARAMA_ANAHTARI, queryFn: a.aramalariGetir });
export const useArama = (id: number | null) =>
  useQuery({ queryKey: [...ARAMA_ANAHTARI, id], queryFn: () => a.aramaGetir(id!), enabled: id != null });
export const useMeta = () => useQuery({ queryKey: ["meta"], queryFn: a.metaGetir, staleTime: 5 * 60_000 });
export const useOnizleme = (f: Filtreler) =>
  useQuery({ queryKey: ["onizleme", f], queryFn: () => a.onizlemeGetir(f), placeholderData: (o) => o });

function useAramaYazimi<G>(fn: (g: G) => Promise<unknown>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ARAMA_ANAHTARI });
      qc.invalidateQueries({ queryKey: ["panel"] });
    },
  });
}

export const useAramaKaydet = (id: number | null) => useAramaYazimi((g: AramaGirdi) => a.aramaKaydet(id, g));
export const useAramaSil = () => useAramaYazimi((id: number) => a.aramaSil(id));
export const useSerbestCevir = () => useMutation({ mutationFn: a.serbestCevir });
