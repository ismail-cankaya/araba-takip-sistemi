"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ILAN_ANAHTARI } from "@/features/ilanlar";
import { TARAMA_ANAHTARI } from "@/features/taramalar";
import { ayarlariGetir, ayarlariYaz, girisBaslat, hasarTercihiGetir, hasarTercihiYaz, oturumGetir } from "./api";

export const useTaramaAyarlari = () => useQuery({ queryKey: ["tarama-ayarlari"], queryFn: ayarlariGetir });
export function useTaramaAyarlariKaydet() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: ayarlariYaz, onSuccess: (a) => qc.setQueryData(["tarama-ayarlari"], a) });
}
export const useOturum = () => useQuery({ queryKey: ["oturum"], queryFn: oturumGetir });
export function useGirisBaslat() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: girisBaslat, onSuccess: () => qc.invalidateQueries({ queryKey: TARAMA_ANAHTARI }) });
}

export const useHasarTercihi = () => useQuery({ queryKey: ["hasar-tercihi"], queryFn: hasarTercihiGetir });
/** Kaydedince ilan listeleri, detaylar ve ana sayfa yeni tercihe göre yeniden yüklenir. */
export function useHasarTercihiKaydet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: hasarTercihiYaz,
    onSuccess: (t) => {
      qc.setQueryData(["hasar-tercihi"], t);
      qc.invalidateQueries({ queryKey: ILAN_ANAHTARI });
      qc.invalidateQueries({ queryKey: ["panel"] });
    },
  });
}
