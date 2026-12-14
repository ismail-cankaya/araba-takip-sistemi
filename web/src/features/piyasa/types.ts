import type { IlanOzet } from "@/features/ilanlar";

export type ModelSatiri = { marka: string | null; model: string | null; marka_anahtar: string; model_anahtar: string; adet: number };
export type MarkaSatiri = { marka: string | null; marka_anahtar: string; model_sayisi: number; adet: number };
export type EgilimDurumu = "yetersiz" | "yatay" | "dusuyor" | "yukseliyor";
export type PiyasaOzeti = {
  aktif_adet: number;
  medyan_fiyat: number | null;
  haftalik: { hafta: string; medyan: number; adet: number }[];
  egilim: { durum: EgilimDurumu; aylik_yuzde: number | null; adet_degisim: number | null; hafta_sayisi: number; yorum: string };
  kalkan_adet: number;
  ortalama_yayin_gun: number | null;
  dagilim: { ilan_id: number; yil: number | null; km: number | null; fiyat: number; sapma_yuzde: number | null }[];
};
export type YilBandi = {
  yil: number; adet: number; en_dusuk: number; dusuk_ust: number | null; ortanca: number; yuksek_alt: number | null;
  en_yuksek: number; az_veri: boolean;
};
export type ModelOzetVerisi = PiyasaOzeti & { yillar: YilBandi[] };
export type HasarSinifi = "hasarsiz" | "boyali" | "degisenli" | "ticari" | "bilinmiyor";
export type FiyatKategorisi = "cok_uygun" | "uygun" | "piyasa" | "pahali" | "cok_pahali";
export type FirsatIlani = IlanOzet & {
  hasar_sinifi: HasarSinifi; sinif_sapma_yuzde: number; fiyat_kategorisi: FiyatKategorisi; sinif_orneklem: number;
  az_veri: boolean; az_veri_nedeni: string | null;
};
/** detay_eksik: detayı taranmadığı (hasarı bilinmediği) için sıralamaya alınmayan yayındaki ilan sayısı. */
export type FirsatListesi = { ilanlar: FirsatIlani[]; toplam: number; detay_eksik?: number; not: string | null };

export const modelAnahtari = (m: ModelSatiri) => `${m.marka_anahtar}/${m.model_anahtar}`;

/** Arayüzde gösterilen az veri sınırı (backend `piyasa.AZ_VERI` ile aynı). */
export const AZ_VERI = 5;
export const FIRSAT_SAYFA = 10;

/** İlanlar listesinin varsayılan görünümüyle aynı kümeden özet (ilgilenilmeyen ve hasar tercihiyle gizlenen dışarıda). */
export type MarkaOzeti = {
  adet: number;
  aktif_adet: number;
  model_sayisi: number;
  /** Yayındaki ilanların medyan fiyatı; arayüzde "ortalama fiyat". */
  medyan_fiyat: number | null;
  /** Model bazında medyan fiyat değişimi, %; ilan karışımındaki değişim fiyat değişimi sayılmaz. */
  degisim_7: number | null;
  degisim_30: number | null;
  firsat: number;
  yeni: number;
};
export type MarkaOzetSatiri = MarkaOzeti & { marka: string | null; marka_anahtar: string };
export type MarkaOzetleri = { toplam: MarkaOzeti; markalar: MarkaOzetSatiri[] };
