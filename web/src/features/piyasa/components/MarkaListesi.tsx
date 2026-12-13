"use client";

import Link from "next/link";
import { ChevronRight } from "lucide-react";
import { sayi } from "@/shared/lib/bicim";
import { EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { useMarkalar } from "../hooks";
import type { MarkaSatiri } from "../types";
import { MarkaLogosu } from "./MarkaLogosu";

export function KartIzgarasi({ children }: { children: React.ReactNode }) {
  return <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{children}</ul>;
}

export function PiyasaKarti({ href, baslik, alt }: { href: string; baslik: string; alt: string }) {
  return (
    <li>
      <Link href={href} className="flex items-center justify-between gap-3 rounded-kart border border-cizgi bg-kart p-4 shadow-kart
                                   transition-colors hover:border-soluk">
        <span className="min-w-0 flex-1">
          <span className="block truncate font-baslik text-xl font-semibold">{baslik}</span>
          <span className="rakam block text-sm text-soluk">{alt}</span>
        </span>
        <ChevronRight className="size-5 shrink-0 text-soluk" aria-hidden />
      </Link>
    </li>
  );
}

function MarkaKarti({ m }: { m: MarkaSatiri }) {
  return (
    <li>
      <Link href={`/piyasa/${encodeURIComponent(m.marka_anahtar)}`}
            className="flex aspect-square flex-col items-center justify-center gap-2 rounded-kart border border-cizgi bg-kart p-3
                       text-center shadow-kart transition-colors hover:border-soluk sm:gap-3">
        <MarkaLogosu anahtar={m.marka_anahtar} ad={m.marka} boyut="buyuk" dekoratif />
        <span className="w-full truncate font-baslik text-lg font-semibold sm:text-xl">{m.marka ?? m.marka_anahtar}</span>
        <span className="rakam -mt-1 text-xs text-soluk sm:-mt-2 sm:text-sm">
          {sayi(m.model_sayisi)} model · {sayi(m.adet)} ilan
        </span>
      </Link>
    </li>
  );
}

export function MarkaListesi() {
  const markalar = useMarkalar();
  return (
    <div className="flex flex-col gap-4">
      <header>
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Piyasa</h1>
        <p className="mt-1 text-soluk">Toplanan tüm ilanlar markaya ve modele göre. Bir marka seçin.</p>
      </header>
      {markalar.isError ? <HataKutusu hata={markalar.error} /> : markalar.isPending ? <Skeleton className="h-48 rounded-kart" /> :
       markalar.data.length === 0 ? (
        <EmptyState baslik="Henüz kayıtlı ilan yok" aciklama="Bir arama ekleyip tarayınca markalar burada görünür." />
      ) : (
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 2xl:grid-cols-6">
          {markalar.data.map((m) => <MarkaKarti key={m.marka_anahtar} m={m} />)}
        </ul>
      )}
    </div>
  );
}
