"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { filtreyiOku, useIlanlar, type IlanOzet } from "@/features/ilanlar";
import { detayGetir } from "./api";
import { detayAnahtari } from "./hooks";

/** İlan listede yoksa (doğrudan açılan link) en çok bu kadar sayfa yüklenip aranır. */
const AZAMI_SAYFA = 4;

export type Komsular = {
  onceki: IlanOzet | null;
  sonraki: IlanOzet | null;
  /** 1'den başlayan sıra; ilan listede bulunamadıysa null. */
  sira: number | null;
  toplam: number | null;
  /** Sonraki ilan henüz yüklenmemiş sayfada; yükleniyor. */
  bekleniyor: boolean;
};

/** Konumu bulma kuralı; listenin kendisinden bağımsız sınanabilsin diye ayrı. */
export function komsulariBul(ilanlar: IlanOzet[], id: number, sonKonum: number | null) {
  const i = ilanlar.findIndex((x) => x.id === id);
  if (i >= 0) return { i, onceki: ilanlar[i - 1] ?? null, sonraki: ilanlar[i + 1] ?? null };
  // İlan listeden düştüyse (ör. İlgilenmiyorum dendi) bıraktığı yerin iki yanı kullanılır.
  if (sonKonum != null) return { i: null, onceki: ilanlar[sonKonum - 1] ?? null, sonraki: ilanlar[sonKonum] ?? null };
  return { i: null, onceki: null, sonraki: null };
}

/** Detaydan gelinen listedeki (filtre sorgusu `liste`) önceki ve sonraki ilan. */
export function useKomsuIlanlar(id: number, liste: string): Komsular {
  const filtre = useMemo(() => filtreyiOku(new URLSearchParams(liste)), [liste]);
  const sorgu = useIlanlar(filtre);
  const qc = useQueryClient();
  const ilanlar = useMemo(() => sorgu.data?.pages.flatMap((s) => s.ogeler) ?? [], [sorgu.data]);

  // Bu ilanın listedeki son bilinen yeri (ilan listeden düşerse komşular kaybolmasın).
  const [son, setSon] = useState<{ id: number; i: number } | null>(null);
  const bulunan = komsulariBul(ilanlar, id, son?.id === id ? son.i : null);
  if (bulunan.i != null && (son?.id !== id || son.i !== bulunan.i)) setSon({ id, i: bulunan.i });

  const sayfaSayisi = sorgu.data?.pages.length ?? 0;
  const sondaMi = bulunan.i != null && bulunan.i === ilanlar.length - 1;
  const araniyor = bulunan.i == null && son?.id !== id && sayfaSayisi < AZAMI_SAYFA;
  const dahaYukle = sorgu.isSuccess && sorgu.hasNextPage && !sorgu.isFetchingNextPage && (sondaMi || araniyor);
  const { fetchNextPage } = sorgu;
  useEffect(() => {
    if (dahaYukle) fetchNextPage();
  }, [dahaYukle, fetchNextPage]);

  // Komşuların detayını önceden al; düğmeye basınca sayfa beklemeden açılır.
  const oncekiId = bulunan.onceki?.id;
  const sonrakiId = bulunan.sonraki?.id;
  useEffect(() => {
    for (const k of [oncekiId, sonrakiId]) {
      if (k != null) qc.prefetchQuery({ queryKey: detayAnahtari(k), queryFn: () => detayGetir(k), staleTime: 30_000 });
    }
  }, [oncekiId, sonrakiId, qc]);

  return {
    onceki: bulunan.onceki,
    sonraki: bulunan.sonraki,
    sira: bulunan.i != null ? bulunan.i + 1 : null,
    toplam: sorgu.data?.pages[0]?.toplam ?? null,
    bekleniyor: sondaMi && sorgu.hasNextPage,
  };
}
