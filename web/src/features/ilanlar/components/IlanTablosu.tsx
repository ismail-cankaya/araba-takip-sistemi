"use client";

import Link from "next/link";
import { km, sayi, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { piyasaMetni, piyasaSinifi } from "@/shared/lib/piyasa";
import { Badge, Foto, HasarSatiri, Plaka } from "@/shared/ui";
import type { IlanOzet } from "../types";
import { IlgilenmiyorumMenusu } from "./IlgilenmiyorumMenusu";
import { yuzde } from "./IlanKarti";
import { TakipDugmesi } from "./TakipDugmesi";

const PIYASA_RENGI = { ucuz: "text-dusus", pahali: "text-turuncu", notr: "text-soluk" };
const TH = "px-3 py-2.5 text-left text-xs font-medium text-soluk";
const SAYI = "text-right rakam whitespace-nowrap";

/** Bilgisayarda yoğun tablo görünümü. */
export function IlanTablosu({ ilanlar }: { ilanlar: IlanOzet[] }) {
  return (
    <div className="overflow-x-auto rounded-kart border border-cizgi bg-kart">
      <table className="w-full border-collapse text-sm">
        <thead className="border-b border-cizgi">
          <tr>
            <th className={TH}><span className="sr-only">Fotoğraf</span></th>
            <th className={TH}>Araç</th>
            <th className={cn(TH, "text-right")}>Yıl</th>
            <th className={cn(TH, "text-right")}>Km</th>
            <th className={cn(TH, "text-right")}>Fiyat</th>
            <th className={TH}>Piyasa</th>
            <th className={TH}>Hasar</th>
            <th className={TH}>İl</th>
            <th className={cn(TH, "text-right")}>Gün</th>
            <th className={TH}><span className="sr-only">İşlemler</span></th>
          </tr>
        </thead>
        <tbody>
          {ilanlar.map((i) => (
            <tr key={i.id} className={cn("border-b border-cizgi last:border-0 hover:bg-zemin/60", i.ilgilenmiyorum && "opacity-55")}>
              <td className="py-2 pl-3"><Foto src={i.resim_url} className="h-12 w-16" /></td>
              <td className="max-w-[340px] px-3 py-2">
                <Link href={`/ilanlar/${i.id}`} className="line-clamp-1 font-semibold hover:underline">{i.model_adi ?? "Adsız ilan"}</Link>
                <div className="mt-1 flex flex-wrap items-center gap-1.5">
                  <Plaka kaynak={i.kaynak} />
                  {i.yeni && <Badge ton="yeni">Yeni</Badge>}
                  {i.detay_eksik && <Badge ton="dikkat">Detay eksik</Badge>}
                  {i.dusus_yuzde != null && i.dusus_yuzde > 0 && <Badge ton="dusus">−%{yuzde(i.dusus_yuzde)}</Badge>}
                  {i.arac_ilan_sayisi > 1 && <span className="text-xs text-soluk">{i.arac_ilan_sayisi} ilan, aynı araç</span>}
                  {i.kisisel_puan != null && <span className="text-xs text-soluk">Uygunluk {i.kisisel_puan}</span>}
                </div>
                {i.uymayan.length > 0 && <div className="mt-0.5 text-xs text-turuncu">Tercihinize uymuyor: {i.uymayan.join(", ")}</div>}
              </td>
              <td className={cn(SAYI, "px-3")}>{i.yil ?? "—"}</td>
              <td className={cn(SAYI, "px-3")}>{i.km != null ? km(i.km) : "—"}</td>
              <td className={cn(SAYI, "px-3")}>
                <span className="font-baslik text-base font-bold">{tl(i.son_fiyat)}</span>
                {i.onceki_fiyat != null && i.onceki_fiyat !== i.son_fiyat && (
                  <s className="block text-xs text-soluk">{tl(i.onceki_fiyat)}</s>
                )}
              </td>
              <td className="px-3 whitespace-nowrap">
                {i.sapma_yuzde != null
                  ? <span className={cn("font-medium", PIYASA_RENGI[piyasaSinifi(i.sapma_yuzde)])}>{piyasaMetni(i.sapma_yuzde)}</span>
                  : <span className="text-soluk">—</span>}
              </td>
              <td className="max-w-[260px] px-3"><HasarSatiri hasar={i.hasar} ihlal={i.hasar_ihlal} /></td>
              <td className="px-3">{i.il ?? "—"}</td>
              <td className={cn(SAYI, "px-3")}>{sayi(i.gun)}</td>
              <td className="pr-2">
                <div className="flex justify-end">
                  <TakipDugmesi id={i.id} takip={i.takip} />
                  <IlgilenmiyorumMenusu ilan={i} />
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
