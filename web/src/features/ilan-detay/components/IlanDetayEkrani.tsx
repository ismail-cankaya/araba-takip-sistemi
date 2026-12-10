"use client";

import { useState, type ReactNode } from "react";
import { ozellikSatiri } from "@/features/ilanlar";
import { Badge, Card, EmptyState, HataKutusu, Plaka, Skeleton, Tabs } from "@/shared/ui";
import { useIlanDetay } from "../hooks";
import { useKomsuIlanlar } from "../komsular";
import { AciklamaBulgulari } from "./AciklamaBulgulari";
import { AyniAracBolumu } from "./AyniAracBolumu";
import { EylemCubugu, Eylemler } from "./EylemCubugu";
import { FiyatBlogu } from "./FiyatBlogu";
import { FiyatGecmisi } from "./FiyatGecmisi";
import { FotoBaslik } from "./FotoBaslik";
import { GezinmeCubugu, GezinmeDugmeleri, useIlanGezinme } from "./IlanGezinme";
import { MaliyetSekmesi } from "./MaliyetSekmesi";
import { AracBilgileri, NotBolumu, PiyasaDegeri } from "./OzetBolumleri";
import { PazarlikSekmesi } from "./PazarlikSekmesi";
import { RaporBolumu } from "./RaporBolumu";
import { SaticiSorulari } from "./SaticiSorulari";

const SEKMELER = [
  { anahtar: "ozet", ad: "Özet" },
  { anahtar: "fiyat", ad: "Fiyat geçmişi" },
  { anahtar: "maliyet", ad: "Maliyet" },
  { anahtar: "pazarlik", ad: "Pazarlık" },
];

function Yukleniyor() {
  return (
    <div className="flex flex-col gap-4" aria-busy="true" aria-label="İlan yükleniyor">
      <Skeleton className="-mx-4 -mt-4 aspect-[4/3] rounded-none lg:mx-0 lg:mt-0 lg:aspect-[16/10] lg:rounded-kart" />
      <Skeleton className="h-8 w-2/3" />
      <Skeleton className="h-24" />
    </div>
  );
}

/** `liste`: gelinen ilan listesinin filtre sorgusu; önceki/sonraki ilan bu listeye göre bulunur. */
export function IlanDetayEkrani({ id, liste = "" }: { id: number; liste?: string }) {
  const komsular = useKomsuIlanlar(id, liste);
  const gez = useIlanGezinme(komsular, liste);
  return (
    <>
      <GezinmeCubugu k={komsular} liste={liste} {...gez} />
      <Icerik id={id} liste={liste} dugmeler={<GezinmeDugmeleri k={komsular} {...gez} />} />
    </>
  );
}

function Icerik({ id, liste, dugmeler }: { id: number; liste: string; dugmeler: ReactNode }) {
  const sorgu = useIlanDetay(id);
  const [sekme, setSekme] = useState("ozet");

  if (sorgu.isPending) return <Yukleniyor />;
  if (sorgu.isError) {
    return sorgu.error.message === "İlan bulunamadı"
      ? <EmptyState baslik="İlan bulunamadı" aciklama="Silinmiş ya da yanlış bir bağlantı olabilir. İlanlar listesine dönün." />
      : <HataKutusu hata={sorgu.error} />;
  }
  const ilan = sorgu.data;
  const ad = ilan.model_adi ?? "Adsız ilan";
  const yayinda = ilan.arac_ilan_sayisi > 1 && ilan.arac_gun != null ? ilan.arac_gun : ilan.gun;

  return (
    <div key={ilan.id} className="pb-20 lg:grid lg:grid-cols-[minmax(0,1fr)_340px] lg:gap-8 lg:pb-0 xl:grid-cols-[minmax(0,1fr)_380px]">
      <div className="flex min-w-0 flex-col gap-4">
        <FotoBaslik resim={ilan.resim_url} ad={ad} liste={liste}>{dugmeler}</FotoBaslik>
        <header className="flex flex-col gap-1.5">
          <div className="flex flex-wrap items-center gap-2 text-sm text-soluk">
            <Plaka kaynak={ilan.kaynak} />
            <span>{yayinda === 0 ? "bugün görüldü" : `${yayinda} gündür yayında`}</span>
            {ilan.yeni && <Badge ton="yeni">Yeni</Badge>}
          </div>
          <h1 className="font-baslik text-2xl leading-tight font-bold tracking-tight lg:text-3xl">{ad}</h1>
          <p className="text-soluk">{ozellikSatiri(ilan)}</p>
        </header>
        <div className="lg:hidden"><FiyatBlogu ilan={ilan} /></div>
        <Tabs sekmeler={SEKMELER} secili={sekme} onSec={setSekme} etiket="İlan bölümleri" className="sticky top-0 z-20 -mx-4 bg-zemin px-4 sm:-mx-6 sm:px-6 lg:mx-0 lg:px-0" />
        <div role="tabpanel" aria-labelledby={`sekme-${sekme}`} className="flex flex-col gap-4">
          {sekme === "ozet" && (
            <>
              <AciklamaBulgulari ilan={ilan} />
              <PiyasaDegeri ilan={ilan} />
              <SaticiSorulari id={ilan.id} />
              <AyniAracBolumu ilan={ilan} />
              <RaporBolumu id={ilan.id} />
              <AracBilgileri ilan={ilan} />
              <NotBolumu key={ilan.notu ?? ""} ilan={ilan} />
            </>
          )}
          {sekme === "fiyat" && <FiyatGecmisi ilan={ilan} />}
          {sekme === "maliyet" && <MaliyetSekmesi id={ilan.id} />}
          {sekme === "pazarlik" && <PazarlikSekmesi id={ilan.id} />}
        </div>
      </div>
      <aside className="hidden lg:block">
        <Card className="sticky top-8 flex flex-col gap-5 p-5">
          <FiyatBlogu ilan={ilan} />
          <Eylemler ilan={ilan} />
        </Card>
      </aside>
      <EylemCubugu ilan={ilan} />
    </div>
  );
}
