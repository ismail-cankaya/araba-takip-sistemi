import type { YilBandi } from "./types";

export type Bant = "dusuk" | "orta" | "yuksek";

/** Alt çeyrek "düşük", üst çeyrek "yüksek", arası "orta"; çeyrek hesaplanamıyorsa (az ilan) hepsi "orta". */
export function bant(fiyat: number, b: YilBandi): Bant {
  if (b.dusuk_ust != null && fiyat <= b.dusuk_ust) return "dusuk";
  if (b.yuksek_alt != null && fiyat >= b.yuksek_alt) return "yuksek";
  return "orta";
}

export const BANT_RENGI: Record<Bant, string> = { dusuk: "var(--dusus)", orta: "var(--soluk)", yuksek: "var(--kirmizi)" };
export const BANT_ADI: Record<Bant, string> = { dusuk: "Düşük", orta: "Orta", yuksek: "Yüksek" };
