export type Tercihler = {
  kurallar: { renkler: string[]; iller: string[]; satici_tipleri: string[]; km_ust: number | null; sapma_ust: number | null; hasarli: boolean };
  nedenler: Record<string, number>; takip_sayisi: number; red_sayisi: number; puan_hazir: boolean; gereken: number;
};
export const SATICI_ADLARI: Record<string, string> = { sahibinden: "Sahibinden", galeri: "Galeri", yetkili_bayi: "Yetkili bayi" };
