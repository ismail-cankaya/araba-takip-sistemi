import type { IlanOzet } from "@/features/ilanlar";
import type { ModelSatiri, PiyasaOzeti } from "@/features/piyasa/types";

export type { ModelSatiri };
export type MarkaSatiri = { marka: string | null; marka_anahtar: string; model_sayisi: number; adet: number };
export type YilBandi = {
  yil: number; adet: number; en_dusuk: number; dusuk_ust: number | null; ortanca: number; yuksek_alt: number | null;
  en_yuksek: number; az_veri: boolean;
};
export type ModelOzetVerisi = PiyasaOzeti & { yillar: YilBandi[] };
export type HasarSinifi = "hasarsiz" | "boyali" | "degisenli" | "bilinmiyor";
export type FiyatKategorisi = "cok_uygun" | "uygun" | "piyasa" | "pahali" | "cok_pahali";
export type FirsatIlani = IlanOzet & {
  hasar_sinifi: HasarSinifi; sinif_sapma_yuzde: number; fiyat_kategorisi: FiyatKategorisi; sinif_orneklem: number;
  az_veri: boolean; az_veri_nedeni: string | null;
};
export type FirsatListesi = { ilanlar: FirsatIlani[]; toplam: number; not: string | null };

/** Arayüzde gösterilen az veri sınırı (backend `piyasa.AZ_VERI` ile aynı). */
export const AZ_VERI = 5;
export const FIRSAT_SAYFA = 10;
