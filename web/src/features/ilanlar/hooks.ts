"use client";

import { useInfiniteQuery, useMutation, useQuery, useQueryClient, type InfiniteData } from "@tanstack/react-query";
import { aramaAdlariGetir, ilanGuncelle, ilanlariGetir } from "./api";
import type { IlanFiltresi } from "./filtre";
import type { IlanGuncelleme, IlanListesi, IlanOzet } from "./types";

export const ILAN_ANAHTARI = ["ilanlar"] as const;
export const SAYFA_ADEDI = 30;

export function useIlanlar(f: IlanFiltresi) {
  return useInfiniteQuery({
    queryKey: [...ILAN_ANAHTARI, "liste", f],
    queryFn: ({ pageParam }) => ilanlariGetir(f, pageParam, SAYFA_ADEDI),
    initialPageParam: 1,
    getNextPageParam: (son, hepsi) => (hepsi.length * SAYFA_ADEDI < son.toplam ? hepsi.length + 1 : undefined),
  });
}

/** Arama seçimi için kısa liste (aramalar özelliğiyle aynı önbellek anahtarı). */
export function useAramaAdlari() {
  return useQuery({ queryKey: ["aramalar"], queryFn: aramaAdlariGetir });
}

type Liste = InfiniteData<IlanListesi>;

/** Takip / ilgilenmiyorum güncellemesi; listede iyimser, sonra ilan sorguları yenilenir. */
export function useIlanGuncelle() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, g }: { id: number; g: IlanGuncelleme }) => ilanGuncelle(id, g),
    onMutate: async ({ id, g }) => {
      await qc.cancelQueries({ queryKey: ILAN_ANAHTARI });
      const onceki: [readonly unknown[], unknown][] = qc.getQueriesData<Liste>({ queryKey: [...ILAN_ANAHTARI, "liste"] });
      const yama = (i: IlanOzet): IlanOzet => (i.id === id ? { ...i, ...g } as IlanOzet : i);
      qc.setQueriesData<Liste>({ queryKey: [...ILAN_ANAHTARI, "liste"] }, (v) =>
        v && { ...v, pages: v.pages.map((s) => ({ ...s, ogeler: s.ogeler.map(yama) })) });
      const detay = [...ILAN_ANAHTARI, "detay", id];
      onceki.push([detay, qc.getQueryData(detay)]);
      qc.setQueryData<IlanOzet>(detay, (v) => v && yama(v));
      return { onceki };
    },
    onError: (_e, _d, ctx) => ctx?.onceki.forEach(([k, v]) => qc.setQueryData(k, v)),
    onSettled: () => {
      qc.invalidateQueries({ queryKey: ILAN_ANAHTARI });
      qc.invalidateQueries({ queryKey: ["panel"] });
    },
  });
}
