"use client";

import Link from "next/link";
import { km, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { Badge, Card, Foto, HasarSatiri, PiyasaGostergesi, Plaka } from "@/shared/ui";
import type { IlanOzet } from "../types";
import { IlgilenmiyorumMenusu } from "./IlgilenmiyorumMenusu";
import { RiskRozetleri } from "./RiskRozetleri";
import { TakipDugmesi } from "./TakipDugmesi";

export const yuzde = (n: number) => n.toLocaleString("tr-TR", { maximumFractionDigits: 1 });

/** Yıl · km · il satırı. */
export function ozellikSatiri(i: Pick<IlanOzet, "yil" | "km" | "il" | "ilce">) {
  return [i.yil, i.km != null ? km(i.km) : null, i.il].filter(Boolean).join(" · ");
}

export function FiyatSatiri({ ilan, buyuk }: { ilan: IlanOzet; buyuk?: boolean }) {
  const eski = ilan.dusus_yuzde != null && ilan.dusus_yuzde > 0 ? ilan.ilk_fiyat
    : ilan.onceki_fiyat != null && ilan.onceki_fiyat !== ilan.son_fiyat ? ilan.onceki_fiyat : null;
  return (
    <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
      <span className={cn("rakam font-baslik font-bold tracking-tight", buyuk ? "text-3xl" : "text-xl")}>{tl(ilan.son_fiyat)}</span>
      {ilan.dusus_yuzde != null && ilan.dusus_yuzde > 0 && <Badge ton="dusus">−%{yuzde(ilan.dusus_yuzde)}</Badge>}
      {eski != null && <s className="rakam text-sm text-soluk">{tl(eski)}</s>}
    </div>
  );
}

/** Liste kartı: fotoğraf, ad, fiyat, piyasa göstergesi; kartın tamamı detaya gider. */
export function IlanKarti({ ilan, kompakt }: { ilan: IlanOzet; kompakt?: boolean }) {
  return (
    <Card as="article" className={cn("relative flex flex-col gap-3 p-3", ilan.ilgilenmiyorum && "opacity-60")}>
      <div className="flex gap-3">
        <Foto src={ilan.resim_url} className={cn("shrink-0", kompakt ? "h-[72px] w-24" : "h-[90px] w-[120px]")} />
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <div className="flex flex-wrap items-center gap-1.5">
            <Plaka kaynak={ilan.kaynak} />
            {ilan.yeni && <Badge ton="yeni">Yeni</Badge>}
            {ilan.satildi && <Badge ton="notr">Satıldı</Badge>}
            {ilan.detay_eksik && <Badge ton="dikkat">Detay eksik</Badge>}
          </div>
          <h3 className="line-clamp-2 font-baslik text-base leading-snug font-semibold">
            <Link href={`/ilanlar/${ilan.id}`} className="after:absolute after:inset-0 after:rounded-kart">
              {ilan.model_adi ?? "Adsız ilan"}
            </Link>
          </h3>
          <p className="truncate text-sm text-soluk">{ozellikSatiri(ilan)}</p>
        </div>
        {!kompakt && (
          <div className="relative z-10 -mt-1 -mr-1 flex shrink-0 flex-col">
            <TakipDugmesi id={ilan.id} takip={ilan.takip} />
            <IlgilenmiyorumMenusu ilan={ilan} />
          </div>
        )}
      </div>
      <FiyatSatiri ilan={ilan} />
      <PiyasaGostergesi sapma={ilan.sapma_yuzde} adil={ilan.adil_deger} kucuk detayEksik={ilan.detay_eksik} />
      <HasarSatiri hasar={ilan.hasar} ihlal={ilan.hasar_ihlal} />
      <RiskRozetleri rozetler={ilan.risk_rozetleri} />
      {(ilan.uymayan.length > 0 || ilan.arac_ilan_sayisi > 1 || ilan.kisisel_puan != null) && (
        <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs">
          {ilan.uymayan.length > 0 && (
            <span className="text-turuncu">Tercihinize uymuyor: {ilan.uymayan.join(", ")}</span>
          )}
          {ilan.arac_ilan_sayisi > 1 && (
            <span className="text-soluk" title="Aynı aracın başka ilanları da var (yeniden yayın ya da diğer site)">
              {ilan.arac_ilan_sayisi} ilan, aynı araç
            </span>
          )}
          {ilan.kisisel_puan != null && (
            <span className="text-soluk" title="Takip ettiğiniz ve reddettiğiniz ilanlara benzerliği (0-100)">
              Uygunluk {ilan.kisisel_puan}
            </span>
          )}
        </div>
      )}
    </Card>
  );
}
