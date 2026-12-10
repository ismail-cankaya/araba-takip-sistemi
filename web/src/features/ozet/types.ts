export type OzetIlani = {
  id: number; ad: string; yil: number | null; km: number | null; fiyat: number; sapma: number | null;
  yeni: boolean; takip: boolean; uyarilar: string[]; eski?: number; dusus_yuzde?: number;
};
export type GunlukOzet = {
  tarih: string; metin: string; yorum: string | null; yorum_kaynagi: string | null; gonderildi: boolean; zaman: string;
  veri: {
    gun: string; kayit: { adet: number; aramalar: string[] }; yeni: number;
    firsat_sayisi: number; firsatlar: OzetIlani[]; dusen_sayisi: number; dusenler: OzetIlani[];
  };
};
