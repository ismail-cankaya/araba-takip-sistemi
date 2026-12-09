"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { isIslemi, taramalariGetir } from "./api";
import { AKTIF_DURUMLAR, type TaramaIsi } from "./types";

export const TARAMA_ANAHTARI = ["taramalar"] as const;

const aktifVar = (isler: TaramaIsi[] | undefined) => !!isler?.some((i) => AKTIF_DURUMLAR.includes(i.durum));

/** Son işler; çalışan iş varken 5 sn'de, yoksa 30 sn'de bir yenilenir. */
export function useTaramalar(adet = 100) {
  return useQuery({
    queryKey: [...TARAMA_ANAHTARI, adet],
    queryFn: () => taramalariGetir(adet),
    refetchInterval: (q) => (aktifVar(q.state.data) ? 5_000 : 30_000),
  });
}

/** Çalışan ya da sıradaki işler, en eskisi önce. */
export function useAktifTarama() {
  const sorgu = useTaramalar(20);
  const aktifler = (sorgu.data ?? [])
    .filter((i) => AKTIF_DURUMLAR.includes(i.durum))
    .sort((a, b) => a.planlanan.localeCompare(b.planlanan));
  return { ...sorgu, aktifler, aktif: aktifler.find((i) => i.durum !== "bekliyor") ?? aktifler[0] ?? null };
}

export function useIsIslemi() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ad }: { id: number; ad: "iptal" | "devam" }) => isIslemi(id, ad),
    onSettled: () => qc.invalidateQueries({ queryKey: TARAMA_ANAHTARI }),
  });
}
