export type ModelSatiri = { marka: string | null; model: string | null; marka_anahtar: string; model_anahtar: string; adet: number };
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
export const modelAnahtari = (m: ModelSatiri) => `${m.marka_anahtar}/${m.model_anahtar}`;

/** Adresteki model listede yoksa (eski ya da yanlış link) ilk modele düşer. */
export function etkinModel(param: string | null, modeller: ModelSatiri[] | undefined): string {
  if (!modeller?.length) return "";
  const anahtarlar = modeller.map(modelAnahtari);
  return param && anahtarlar.includes(param) ? param : anahtarlar[0];
}
