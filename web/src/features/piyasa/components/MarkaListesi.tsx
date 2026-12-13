"use client";

import Link from "next/link";
import { ChevronRight } from "lucide-react";
import { sayi } from "@/shared/lib/bicim";
import { EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { useMarkalar } from "../hooks";
import { MarkaLogosu } from "./MarkaLogosu";

export function KartIzgarasi({ children }: { children: React.ReactNode }) {
  return <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{children}</ul>;
}

export function PiyasaKarti({ href, baslik, alt, ikon }: { href: string; baslik: string; alt: string; ikon?: React.ReactNode }) {
  return (
    <li>
      <Link href={href} className="flex items-center justify-between gap-3 rounded-kart border border-cizgi bg-kart p-4 shadow-kart
                                   transition-colors hover:border-soluk">
        {ikon}
        <span className="min-w-0 flex-1">
          <span className="block truncate font-baslik text-xl font-semibold">{baslik}</span>
          <span className="rakam block text-sm text-soluk">{alt}</span>
        </span>
        <ChevronRight className="size-5 shrink-0 text-soluk" aria-hidden />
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
        <KartIzgarasi>
          {markalar.data.map((m) => (
            <PiyasaKarti key={m.marka_anahtar} href={`/piyasa/${encodeURIComponent(m.marka_anahtar)}`}
                         baslik={m.marka ?? m.marka_anahtar} alt={`${sayi(m.model_sayisi)} model · ${sayi(m.adet)} ilan`}
                         ikon={<MarkaLogosu anahtar={m.marka_anahtar} ad={m.marka} dekoratif />} />
          ))}
        </KartIzgarasi>
      )}
    </div>
  );
}
