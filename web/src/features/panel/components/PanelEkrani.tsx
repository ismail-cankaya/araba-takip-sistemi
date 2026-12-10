"use client";

import { CalendarClock, CalendarOff } from "lucide-react";
import Link from "next/link";
import { IlanKarti } from "@/features/ilanlar";
import { AktifTaramaDurumu, MOD_ADLARI } from "@/features/taramalar";
import { ileriZaman } from "@/shared/lib/bicim";
import { Logo } from "@/shared/layout/Logo";
import { EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { usePanel } from "../hooks";
import type { PanelVerisi } from "../types";
import { OzetSayilari } from "./OzetSayilari";
import { YeniIlanSeridi } from "./YeniIlanSeridi";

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

function Baslik({ children, yol, metin }: { children: string; yol: string; metin: string }) {
  return (
    <div className="mb-3 flex items-baseline justify-between gap-3">
      <h2 className="font-baslik text-xl font-bold">{children}</h2>
      <Link href={yol} className="text-sm font-medium text-plaka hover:underline">{metin}</Link>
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
          <TaramaSeridi v={sorgu.data} />
          <OzetSayilari v={sorgu.data} />
          <div className="grid gap-6 lg:grid-cols-2 lg:gap-8">
            <section aria-label="Fiyatı düşenler" className="min-w-0">
              <Baslik yol="/ilanlar?durum=dusen" metin="Tümü">Fiyatı düşenler</Baslik>
              {sorgu.data.dusenler.length === 0 ? (
                <EmptyState baslik="Fiyatı düşen ilan yok"
                            aciklama="Takip ettiğiniz aramalarda fiyat düştüğünde burada en çok düşenler görünür." />
              ) : (
                <ul className="flex flex-col gap-3">
                  {sorgu.data.dusenler.map((i) => <li key={i.id}><IlanKarti ilan={i} liste="durum=dusen" /></li>)}
                </ul>
              )}
            </section>
            <section aria-label="Yeni ilanlar" className="min-w-0">
              <Baslik yol="/ilanlar?durum=yeni" metin="Tümü">Yeni ilanlar</Baslik>
              {sorgu.data.yeniler.length === 0 ? (
                <EmptyState baslik="Yeni ilan yok" aciklama="Son iki günde yeni ilan görülmedi. Bir tarama başlatabilirsiniz."
                            eylem={<Link href="/aramalar" className="font-medium text-plaka hover:underline">Aramalara git</Link>} />
              ) : <YeniIlanSeridi ilanlar={sorgu.data.yeniler} />}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
