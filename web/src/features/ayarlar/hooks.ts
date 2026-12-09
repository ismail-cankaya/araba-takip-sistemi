"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { TARAMA_ANAHTARI } from "@/features/taramalar";
import { ayarlariGetir, ayarlariYaz, girisBaslat, oturumGetir } from "./api";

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
