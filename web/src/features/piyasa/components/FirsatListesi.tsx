"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import { IlanKarti } from "@/features/ilanlar";
import { cn } from "@/shared/lib/cn";
import { Badge, Button, EmptyState, HataKutusu, Skeleton, type BadgeTon } from "@/shared/ui";
import { useFirsatlar } from "../hooks";
import type { FirsatIlani, FiyatKategorisi, HasarSinifi } from "../types";

const KATEGORI: Record<FiyatKategorisi, { ad: string; ton: BadgeTon }> = {
  cok_uygun: { ad: "Çok uygun", ton: "dusus" },
  uygun: { ad: "Uygun", ton: "dusus" },
  piyasa: { ad: "Piyasa fiyatı", ton: "notr" },
  pahali: { ad: "Pahalı", ton: "dikkat" },
  cok_pahali: { ad: "Çok pahalı", ton: "dikkat" },
};
const SINIF: Record<HasarSinifi, string> = {
  hasarsiz: "hasarsız", boyali: "boyalı", degisenli: "değişenli", ticari: "taksi/ticari/kiralık geçmişli",
  bilinmiyor: "hasarı bilinmeyen",
};

const yuzde = (n: number) => Math.abs(n).toLocaleString("tr-TR", { maximumFractionDigits: 1 });

/** "Çok uygun · değişenli benzerlerinden %12,4 ucuz" */
export function firsatMetni(i: FirsatIlani): string {
  const s = i.sinif_sapma_yuzde;
  const fark = Math.abs(s) < 0.05 ? "benzerleriyle aynı fiyatta"
    : `benzerlerinden %${yuzde(s)} ${s < 0 ? "ucuz" : "pahalı"}`;
  return `${KATEGORI[i.fiyat_kategorisi].ad} · ${SINIF[i.hasar_sinifi]} ${fark}`;
}

function FirsatKarti({ ilan, sira }: { ilan: FirsatIlani; sira: number }) {
  const k = KATEGORI[ilan.fiyat_kategorisi];
  return (
    <li className="flex flex-col gap-1.5">
      <div className="flex flex-wrap items-center gap-1.5 text-sm">
        <span className="rakam w-6 text-soluk">{sira}.</span>
        <Badge ton={k.ton}>{k.ad}</Badge>
        {ilan.az_veri && <Badge ton="dikkat">Az veri</Badge>}
        <span className={cn(ilan.sinif_sapma_yuzde < 0 ? "text-dusus" : "text-soluk")}>{firsatMetni(ilan).split(" · ")[1]}</span>
      </div>
      <IlanKarti ilan={ilan} />
      {ilan.az_veri && ilan.az_veri_nedeni && (
        <p className="text-xs text-soluk">Karşılaştırma zayıf: {ilan.az_veri_nedeni}.</p>
      )}
    </li>
  );
}

export function FirsatListesi({ marka, model }: { marka: string; model: string }) {
  const sorgu = useFirsatlar(marka, model);
  const isaretci = useRef<HTMLDivElement>(null);
  const { hasNextPage, isFetchingNextPage, fetchNextPage } = sorgu;

  useEffect(() => {
    const el = isaretci.current;
    if (!el || !hasNextPage || typeof IntersectionObserver === "undefined") return;
    const g = new IntersectionObserver((girdiler) => {
      if (girdiler.some((x) => x.isIntersecting) && !isFetchingNextPage) fetchNextPage();
    }, { rootMargin: "400px 0px" });
    g.observe(el);
    return () => g.disconnect();
  }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

  if (sorgu.isPending) return <Skeleton className="h-48 rounded-kart" />;
  if (sorgu.isError) return <HataKutusu hata={sorgu.error} />;
  const ilanlar = sorgu.data.pages.flatMap((s) => s.ilanlar);
  const not = sorgu.data.pages[0]?.not;
  const eksik = sorgu.data.pages[0]?.detay_eksik ?? 0;
  const eksikNotu = eksik > 0 && (
    <p className="text-sm text-soluk">
      {eksik} ilanın detayı eksik, sıralamaya alınmadı: hasar durumu bilinmeden karşılaştırmak yanıltır.{" "}
      <Link href="/taramalar" className="font-medium text-plaka hover:underline">Eksik detayları tara</Link>
    </p>
  );
  if (ilanlar.length === 0) {
    return (
      <div className="flex flex-col gap-3">
        <EmptyState baslik="Sıralanacak ilan yok" aciklama={not ?? "Yayında karşılaştırılabilecek ilan bulunamadı."} />
        {eksikNotu}
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-3">
      {eksikNotu}
      <ul className="grid gap-4 lg:grid-cols-2">
        {ilanlar.map((i, n) => <FirsatKarti key={i.id} ilan={i} sira={n + 1} />)}
      </ul>
      {hasNextPage && (
        <>
          <div ref={isaretci} aria-hidden className="h-1" />
          <Button className="self-center" yukleniyor={isFetchingNextPage} onClick={() => fetchNextPage()}>Daha fazla göster</Button>
        </>
      )}
      {sorgu.isFetchNextPageError && <HataKutusu hata="Sonraki ilanlar alınamadı; yeniden deneyin." />}
    </div>
  );
}
