"use client";

import Link from "next/link";
import { ChevronLeft } from "lucide-react";
import { sayi } from "@/shared/lib/bicim";
import { EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { useMarkaModelleri } from "../hooks";
import { KartIzgarasi, PiyasaKarti } from "./MarkaListesi";
import { MarkaLogosu } from "./MarkaLogosu";

export function GeriBaglantisi({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="inline-flex items-center gap-1 text-sm text-soluk hover:text-yazi">
      <ChevronLeft className="size-4" aria-hidden />{children}
    </Link>
  );
}

export function ModelListesi({ marka }: { marka: string }) {
  const modeller = useMarkaModelleri(marka);
  const ad = modeller.data?.[0]?.marka ?? marka;
  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-1">
        <GeriBaglantisi href="/piyasa">Tüm markalar</GeriBaglantisi>
        <div className="flex items-center gap-3">
          <MarkaLogosu anahtar={marka} ad={ad} className="size-12" />
          <h1 className="font-baslik text-3xl font-bold tracking-tight">{ad}</h1>
        </div>
      </header>
      {modeller.isError ? <HataKutusu hata={modeller.error} /> : modeller.isPending ? <Skeleton className="h-48 rounded-kart" /> :
       modeller.data.length === 0 ? (
        <EmptyState baslik="Bu markada ilan yok" aciklama="Adres eski olabilir; tüm markalara dönüp yeniden seçin." />
      ) : (
        <KartIzgarasi>
          {modeller.data.map((m) => (
            <PiyasaKarti key={m.model_anahtar}
                         href={`/piyasa/${encodeURIComponent(m.marka_anahtar)}/${encodeURIComponent(m.model_anahtar)}`}
                         baslik={m.model ?? m.model_anahtar} alt={`${sayi(m.adet)} ilan`} />
          ))}
        </KartIzgarasi>
      )}
    </div>
  );
}
