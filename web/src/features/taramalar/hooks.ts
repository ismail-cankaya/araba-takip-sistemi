"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { analizKuyruguGetir, ayarlariGetir, ayarlariYaz, eksikDetaylariGetir, isIslemi, taramalariGetir } from "./api";
import { AKTIF_DURUMLAR, type GenelTaramaAyarlari, type TaramaIsi } from "./types";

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

export const AYAR_ANAHTARI = ["tarama-ayarlari"] as const;

export const useTaramaAyarlari = () => useQuery({ queryKey: AYAR_ANAHTARI, queryFn: ayarlariGetir });

export function useTaramaAyarlariKaydet() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: ayarlariYaz, onSuccess: (a) => qc.setQueryData(AYAR_ANAHTARI, a) });
}

/** Site aç/kapa: ekranda hemen değişir, kaydedilemezse eski hâline döner. */
export function useSiteAc() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ site, acik }: { site: string; acik: boolean }) => {
      const a = qc.getQueryData<GenelTaramaAyarlari>(AYAR_ANAHTARI) ?? await ayarlariGetir();
      return ayarlariYaz({ ...a, siteler: { ...a.siteler, [site]: acik } });
    },
    onMutate: async ({ site, acik }) => {
      await qc.cancelQueries({ queryKey: AYAR_ANAHTARI });
      const onceki = qc.getQueryData<GenelTaramaAyarlari>(AYAR_ANAHTARI);
      if (onceki) qc.setQueryData(AYAR_ANAHTARI, { ...onceki, siteler: { ...onceki.siteler, [site]: acik } });
      return { onceki };
    },
    onError: (_h, _d, baglam) => { if (baglam?.onceki) qc.setQueryData(AYAR_ANAHTARI, baglam.onceki); },
    onSuccess: (a) => qc.setQueryData(AYAR_ANAHTARI, a),
  });
}

export const EKSIK_ANAHTARI = [...TARAMA_ANAHTARI, "eksik"] as const;

/** Detayı eksik ilan sayıları; tarama sürerken azaldığı için 30 sn'de bir yenilenir. */
export const useEksikDetaylar = () =>
  useQuery({ queryKey: EKSIK_ANAHTARI, queryFn: eksikDetaylariGetir, refetchInterval: 30_000 });

/** Otomatik analiz kuyruğu; çalışırken 10 sn'de, değilken dakikada bir yenilenir. */
export function useAnalizKuyrugu() {
  return useQuery({
    queryKey: ["analiz-kuyrugu"],
    queryFn: analizKuyruguGetir,
    refetchInterval: (q) => (q.state.data?.calisiyor ? 10_000 : 60_000),
  });
}
