"use client";

import { CalendarClock, CalendarOff } from "lucide-react";
import Link from "next/link";
import { AktifTaramaDurumu, MOD_ADLARI } from "@/features/taramalar";
import { ileriZaman } from "@/shared/lib/bicim";
import { Logo } from "@/shared/layout/Logo";
import { HataKutusu, Skeleton } from "@/shared/ui";
import { usePanel } from "../hooks";
import type { PanelVerisi } from "../types";
import { FirsatKartlari } from "./FirsatKartlari";
import { PiyasaGenel } from "./PiyasaGenel";
import { TaramaOzeti } from "./TaramaOzeti";

const bugun = () =>
  new Date().toLocaleDateString("tr-TR", { timeZone: "Europe/Istanbul", day: "numeric", month: "long", weekday: "long" });

function TaramaSeridi({ v }: { v: PanelVerisi }) {
  if (v.aktif_tarama) return <AktifTaramaDurumu yerlesim="serit" />;
  const satir = "flex items-center gap-3 rounded-dugme border border-cizgi bg-kart px-4 py-3";
  if (!v.sonraki_tarama) {
    return (
      <div className={satir}>
        <CalendarOff className="size-5 shrink-0 text-soluk" aria-hidden />
        <div className="min-w-0 flex-1">
          <p className="font-medium">Otomatik tarama kapalı</p>
          <p className="text-sm text-soluk">Bir aramada programı açın; sistem siteleri kendisi tarasın.</p>
        </div>
        <Link href="/aramalar" className="shrink-0 font-medium text-plaka hover:underline">Programı aç</Link>
      </div>
    );
  }
  const s = v.sonraki_tarama;
  return (
    <div className={satir}>
      <CalendarClock className="size-5 shrink-0 text-soluk" aria-hidden />
      <div className="min-w-0">
        <p className="font-medium">Sonraki tarama: {ileriZaman(s.zaman)}, {(MOD_ADLARI[s.mod] ?? s.mod).toLowerCase()}</p>
        <p className="truncate text-sm text-soluk">{s.arama_adi} araması</p>
      </div>
    </div>
  );
}

export function PanelEkrani() {
  const sorgu = usePanel();
  return (
    <div className="flex flex-col gap-5">
      <div className="lg:hidden"><Logo /></div>
      <header>
        <p className="text-soluk" suppressHydrationWarning>{bugun()}</p>
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Bugünün özeti</h1>
      </header>
      {sorgu.isPending ? (
        <div className="flex flex-col gap-3" aria-busy="true" aria-label="Özet yükleniyor">
          <Skeleton className="h-14" />
          <div className="grid grid-cols-3 gap-2"><Skeleton className="h-24" /><Skeleton className="h-24" /><Skeleton className="h-24" /></div>
          <Skeleton className="h-48" />
        </div>
      ) : sorgu.isError ? <HataKutusu hata={sorgu.error} /> : (
        <>
          <FirsatKartlari firsatlar={sorgu.data.firsatlar} toplam={sorgu.data.firsat_sayisi} />
          <PiyasaGenel yeniSayisi={sorgu.data.yeni_sayisi} dusenSayisi={sorgu.data.dusen_sayisi} />
          <TaramaOzeti taramalar={sorgu.data.son_taramalar} eksik={sorgu.data.eksik_detay_sayisi} />
          <TaramaSeridi v={sorgu.data} />
        </>
      )}
    </div>
  );
}
