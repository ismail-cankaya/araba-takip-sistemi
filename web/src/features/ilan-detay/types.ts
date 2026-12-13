import type { IlanOzet, RiskProfili } from "@/features/ilanlar";

export type AciklamaAlanlari = {
  hasar_kaydi: boolean | null;
  tramer_tutari: number | null;
  agir_hasar: boolean | null;
  boyali_parcalar: string[] | null;
  lokal_boyali_parcalar: string[] | null;
  degisen_parcalar: string[] | null;
  ekspertiz_var: boolean | null;
  takas: boolean | null;
  acil: boolean | null;
  pazarlik: boolean | null;
  sinyaller: string[];
};

export type AracIlani = {
  id: number; kaynak: string; url: string; model_adi: string | null; yil: number | null; km: number | null;
  renk: string | null; il: string | null; son_fiyat: number; ilk_gorulme: string; son_gorulme: string;
};

export type FiyatNoktasi = { zaman: string; fiyat: number; ilan_id: number | null; kaynak: string | null };

export type IlanDetay = IlanOzet & {
  notu: string | null;
  fiyat_gecmisi: FiyatNoktasi[];
  aramalar: { id: number; ad: string }[];
  ayni_arac: AracIlani[];
  olasi_ayni: AracIlani[];
  arac_gun: number | null;
  degerleme: { adil_deger: number; alt: number; ust: number; sapma_yuzde: number; orneklem: number; uyari: string | null } | null;
  degerleme_yetersiz: { orneklem: number; gereken: number } | null;
  aciklama: AciklamaBilgi | null;
  fotograflar?: FotografOzeti | null;
  risk?: RiskProfili | null;
};

export type EkspertizOkumasi = { parcalar: Partial<Record<string, "orijinal" | "lokal" | "boyali" | "degisen">>; okunabilir: boolean };
export type TramerOkumasi = {
  kayitlar: { tarih: string | null; tutar: number }[];
  toplam: number | null;
  hasar_kaydi_yok: boolean;
  okunabilir: boolean;
};
export type BelgeOkumasi<T> = { url: string; sira: number; aktif: boolean; okuma: T | null; zaman: string | null };

/** Fotoğrafların yerel görsel modelle analizi. */
export type FotografOzeti = {
  toplam: number;
  analiz_edilen: number;
  bekleyen: number;
  hatali: number;
  siniflar: Record<string, number>;
  ekspertiz: BelgeOkumasi<EkspertizOkumasi>[];
  tramer: BelgeOkumasi<TramerOkumasi>[];
  calisiyor: boolean;
  model: string;
  zaman: string | null;
};

/** Açıklamadan kuralla (ya da doğrulanmış model sonucuyla) çıkarılan, metinden alıntılı bulgu. */
export type AlintiliBulgu = {
  tur: string;
  deger: unknown;
  alinti: string;
  yontem: "kural" | "model";
  guven: "yuksek" | "orta";
  ton: "iyi" | "dikkat" | "bilgi";
};

export type AciklamaBilgi = {
  durum: string;
  kaynak: string;
  alanlar: AciklamaAlanlari;
  hata: string | null;
  zaman: string;
  bulgular?: AlintiliBulgu[];
  ozet?: string | null;
  ozet_kaynak?: string | null;
  ham_metin?: string | null;
  surum_sayisi?: number;
};

export type SoruListesi = { kural: string[]; ai: string[] | null; ai_kullanilabilir: boolean };

export type MaliyetKalemi = { anahtar: string; ad: string; tutar: number | null; aciklama: string };
export type MaliyetOzeti = {
  yillik_km: number; kalemler: MaliyetKalemi[]; yillik_toplam: number; aylik: number; km_basi: number; eksik: string[];
};

export type PazarlikOnerisi = { indirim_yuzde: number; acilis: number; hedef: number; vazgecme: number; gerekceler: string[] };

export type RaporTuru = "tramer" | "ekspertiz";
export type RaporSonucu = {
  id: number; tur: RaporTuru; yorumlar: string[]; kaynak: string; durum: string; zaman: string;
  alanlar: { toplam_tramer: number | null; km: number | null; parcalar: { parca: string; durum: string }[] };
};

export const SATICI_ADLARI: Record<string, string> = { sahibinden: "Sahibinden", galeri: "Galeri", yetkili_bayi: "Yetkili bayi" };
