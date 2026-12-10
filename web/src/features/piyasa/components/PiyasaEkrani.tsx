"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { sayi, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { Bolum, Card, EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { egilimMetni } from "../egilim";
import { useModeller, usePiyasa } from "../hooks";
import { modelAnahtari, type PiyasaOzeti } from "../types";
import { ModelSecimi } from "./ModelSecimi";
import { DagilimGrafigi, HaftalikGrafik } from "./PiyasaGrafikleri";

function Kutucuk({ ad, deger }: { ad: string; deger: string }) {
  return (
    <Card className="p-4">
      <p className="text-sm text-soluk">{ad}</p>
      <p className="rakam mt-1 font-baslik text-2xl font-bold">{deger}</p>
    </Card>
  );
}

function Egilim({ p }: { p: PiyasaOzeti }) {
  const e = p.egilim;
  const renk = e.durum === "dusuyor" ? "text-dusus" : e.durum === "yukseliyor" ? "text-kirmizi" : "";
  return (
    <Bolum baslik="Ne zaman almalı?">
      {e.aylik_yuzde != null && <p className={cn("font-baslik text-xl font-bold", renk)}>{egilimMetni(e.aylik_yuzde)}</p>}
      <p className="mt-1">{e.yorum}</p>
      <p className="mt-2 text-sm text-soluk">
        Son {Math.max(e.hafta_sayisi, 1)} haftanın medyan ilan fiyatına göre. Mevsimsel etkiler için en az bir yıllık veri gerekir; tek bir
        haftadaki az sayıda ilan eğilimi yanıltabilir.
      </p>
    </Bolum>
  );
}

export function PiyasaEkrani() {
  const router = useRouter();
  const params = useSearchParams();
  const modeller = useModeller();
  const ilk = modeller.data?.[0];
  const etkin = params.get("model") || (ilk ? modelAnahtari(ilk) : "");
  const piyasa = usePiyasa(etkin);
  const p = piyasa.data;

  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Piyasa</h1>
        {modeller.data && modeller.data.length > 0 && (
          <div className="w-full sm:w-80">
            <ModelSecimi modeller={modeller.data} deger={etkin} degisti={(v) => router.replace(`/piyasa?model=${encodeURIComponent(v)}`)} />
          </div>
        )}
      </header>
      {modeller.isError ? <HataKutusu hata={modeller.error} /> : modeller.isPending ? <Skeleton className="h-64 rounded-kart" /> :
       modeller.data.length === 0 ? <EmptyState baslik="Henüz kayıtlı ilan yok" aciklama="Bir arama ekleyip tarayınca model bazında piyasa burada görünür." /> :
       piyasa.isError ? <HataKutusu hata={piyasa.error} /> : !p ? <Skeleton className="h-64 rounded-kart" /> : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Kutucuk ad="Yayındaki ilan" deger={sayi(p.aktif_adet)} />
            <Kutucuk ad="Medyan ilan fiyatı" deger={tl(p.medyan_fiyat)} />
            <Kutucuk ad="Muhtemelen kalkan" deger={sayi(p.kalkan_adet)} />
            <Kutucuk ad="Ort. yayında kalma" deger={p.ortalama_yayin_gun != null ? `${p.ortalama_yayin_gun} gün` : "—"} />
          </div>
          <Egilim p={p} />
          <div className="grid gap-4 xl:grid-cols-2">
            <HaftalikGrafik p={p} />
            <DagilimGrafigi p={p} />
          </div>
          <p className="text-sm text-soluk">
            Fiyatlar ilan fiyatıdır, satış fiyatı değildir. &quot;Muhtemelen kalkan&quot; ve yayında kalma süresi tahmindir: 14 gündür görülmeyen
            ilan kalkmış sayılır.
          </p>
        </>
      )}
    </div>
  );
}
