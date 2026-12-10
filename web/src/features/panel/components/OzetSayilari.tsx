import Link from "next/link";
import { cn } from "@/shared/lib/cn";
import type { PanelVerisi } from "../types";

const KUTU = "flex min-h-24 flex-col justify-between rounded-kart border border-cizgi bg-kart p-4 shadow-kart hover:border-soluk";

export function OzetSayilari({ v }: { v: PanelVerisi }) {
  const ogeler = [
    { sayi: v.yeni_sayisi, ad: "yeni ilan", yol: "/ilanlar?durum=yeni", renk: "", isaret: "bg-sinyal" },
    { sayi: v.dusen_sayisi, ad: "fiyatı düştü", yol: "/ilanlar?durum=dusen", renk: "text-dusus", isaret: "bg-dusus" },
    { sayi: v.firsat_sayisi, ad: "piyasanın altında", yol: "/ilanlar?durum=firsat", renk: "text-dusus", isaret: "bg-ucuz-bolge" },
  ];
  return (
    <div className="grid grid-cols-3 gap-2 sm:gap-3">
      {ogeler.map((o) => (
        <Link key={o.yol} href={o.yol} className={KUTU} aria-label={`${o.sayi} ${o.ad}`}>
          <span aria-hidden className={cn("h-1 w-6 rounded-full", o.isaret)} />
          <span className="flex flex-col">
            <span className={cn("rakam font-baslik text-3xl leading-none font-bold sm:text-4xl", o.renk)}>{o.sayi}</span>
            <span className="mt-1 min-h-9 text-sm leading-tight text-soluk">{o.ad}</span>
          </span>
        </Link>
      ))}
    </div>
  );
}
