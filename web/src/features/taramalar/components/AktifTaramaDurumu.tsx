"use client";

import { Radar, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { cn } from "@/shared/lib/cn";
import { Progress } from "@/shared/ui";
import { useAktifTarama } from "../hooks";
import { ilerlemeOrani, SITE_ADLARI, type TaramaIsi } from "../types";

function metin(i: TaramaIsi): { baslik: string; ayrinti: string } {
  const ad = i.arama_adi ?? "sahibinden girişi";
  if (i.durum === "kullanici_bekleniyor") return { baslik: "Tarama sizi bekliyor", ayrinti: i.sebep ?? ad };
  if (i.durum === "bekliyor") return { baslik: "Tarama sırada", ayrinti: `${ad} · ${SITE_ADLARI[i.site]}` };
  return { baslik: `Taranıyor: ${ad}`, ayrinti: `${SITE_ADLARI[i.site]}${i.ilerleme ? ` · ${i.ilerleme}` : ""}` };
}

/** Çalışan taramanın kısa durumu; yoksa hiçbir şey göstermez. */
export function AktifTaramaDurumu({ yerlesim }: { yerlesim: "yan" | "serit" }) {
  const { aktif, aktifler } = useAktifTarama();
  if (!aktif) return null;
  const { baslik, ayrinti } = metin(aktif);
  const bekliyor = aktif.durum === "kullanici_bekleniyor";
  const oran = ilerlemeOrani(aktif.ilerleme);
  return (
    <Link href="/taramalar"
          className={cn("block rounded-dugme border px-3 py-2.5 hover:bg-zemin",
                        bekliyor ? "border-turuncu bg-turuncu-zemin" : "border-cizgi bg-kart",
                        yerlesim === "serit" && "px-4 py-3")}>
      <span className="flex items-center gap-2 text-sm font-semibold">
        {bekliyor
          ? <TriangleAlert className="size-4 shrink-0 text-turuncu" aria-hidden />
          : <Radar className="size-4 shrink-0 animate-pulse text-plaka" aria-hidden />}
        <span className="truncate">{baslik}</span>
        {aktifler.length > 1 && <span className="ml-auto text-xs font-normal text-soluk">+{aktifler.length - 1}</span>}
      </span>
      <span className="mt-0.5 block truncate text-xs text-soluk">{ayrinti}</span>
      {aktif.durum === "calisiyor" && oran != null && <Progress oran={oran} className="mt-2" etiket="Tarama ilerlemesi" />}
    </Link>
  );
}
