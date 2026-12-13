"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ILAN_ANAHTARI } from "@/features/ilanlar";
import * as a from "./api";
import type { RaporTuru } from "./types";

export const detayAnahtari = (id: number) => [...ILAN_ANAHTARI, "detay", id] as const;

export function useIlanDetay(id: number) {
  return useQuery({
    queryKey: detayAnahtari(id), queryFn: () => a.detayGetir(id),
    // fotoğraf analizi arka planda sürerken sonuçlar geldikçe görünsün
    refetchInterval: (q) => (q.state.data?.fotograflar?.calisiyor ? 4000 : false),
  });
}

export const useSorular = (id: number) =>
  useQuery({ queryKey: [...detayAnahtari(id), "sorular"], queryFn: () => a.sorularGetir(id) });

export function useAiSorulari(id: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => a.aiSorulari(id),
    onSuccess: (s) => qc.setQueryData([...detayAnahtari(id), "sorular"], s),
  });
}

export const useMaliyet = (id: number, yillikKm: number | null) =>
  useQuery({ queryKey: [...detayAnahtari(id), "maliyet", yillikKm], queryFn: () => a.maliyetGetir(id, yillikKm),
             placeholderData: keepPreviousData });

export const usePazarlik = (id: number) =>
  useQuery({ queryKey: [...detayAnahtari(id), "pazarlik"], queryFn: () => a.pazarlikGetir(id) });

export const useRaporlar = (id: number) =>
  useQuery({ queryKey: [...detayAnahtari(id), "raporlar"], queryFn: () => a.raporlarGetir(id) });

export function useRaporGonder(id: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ tur, metin }: { tur: RaporTuru; metin: string }) => a.raporGonder(id, tur, metin),
    onSuccess: () => qc.invalidateQueries({ queryKey: [...detayAnahtari(id), "raporlar"] }),
  });
}

/** Detayı değiştiren yazma işlemleri; yanıt yeni detaydır. */
function useDetayYazimi<G>(id: number, fn: (g: G) => Promise<unknown>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSettled: () => qc.invalidateQueries({ queryKey: ILAN_ANAHTARI }),
  });
}

export const useNotKaydet = (id: number) => useDetayYazimi(id, (notu: string) => a.notKaydet(id, notu));
export const useAyniArac = (id: number) =>
  useDetayYazimi(id, (g: { tur: "birlestir" | "ayir"; digerId: number }) =>
    g.tur === "birlestir" ? a.ayniAracBirlestir(id, g.digerId) : a.aractanAyir(g.digerId));
export const useAciklamaAnalizi = (id: number) =>
  useDetayYazimi(id, (g: { kaynak: string; url: string; metin: string }) => a.aciklamaGonder(g.kaynak, g.url, g.metin));

export function useFotografAnalizi(id: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => a.fotografAnalizi(id),
    onSettled: () => qc.invalidateQueries({ queryKey: detayAnahtari(id) }),
  });
}
