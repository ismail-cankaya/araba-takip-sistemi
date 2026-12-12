"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import { SiteSecimi } from "@/features/taramalar";
import { dugmeSinifi, EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { useAramalar } from "../hooks";
import { AramaKarti } from "./AramaKarti";

export function AramalarEkrani() {
  const sorgu = useAramalar();
  return (
    <div className="flex flex-col gap-4">
      <header className="flex items-center justify-between gap-3">
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Aramalar</h1>
        <Link href="/aramalar/yeni" className={dugmeSinifi("birincil")}><Plus className="size-4" aria-hidden />Yeni arama</Link>
      </header>
      <SiteSecimi />
      {sorgu.isPending ? <Skeleton className="h-48 rounded-kart" /> : sorgu.isError ? (
        <HataKutusu hata={`Aramalar alınamadı: ${sorgu.error.message}. Sistem çalışmıyor olabilir.`} />
      ) : sorgu.data.length === 0 ? (
        <EmptyState baslik="Henüz arama yok" aciklama="Ne aradığınızı tanımlayın; sistem ilanları toplayıp fiyatlarını izlesin."
                    eylem={<Link href="/aramalar/yeni" className={dugmeSinifi("birincil")}>İlk aramayı ekle</Link>} />
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">{sorgu.data.map((a) => <AramaKarti key={a.id} a={a} />)}</div>
      )}
    </div>
  );
}
