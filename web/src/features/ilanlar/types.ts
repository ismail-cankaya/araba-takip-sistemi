import type { HasarDurumu, HasarOzeti } from "@/shared/lib/hasar";

export type IlanOzet = {
  id: number;
  kaynak: string;
  kaynak_ilan_no: string;
  url: string;
  model_adi: string | null;
  marka: string | null;
  model: string | null;
  seri: string | null;
  yil: number | null;
  km: number | null;
  yakit: string | null;
  vites: string | null;
  renk: string | null;
  son_fiyat: number;
  ilk_fiyat: number;
  onceki_fiyat: number | null;
  dusus_yuzde: number | null;
  il: string | null;
  ilce: string | null;
  satici_tipi: string | null;
  resim_url: string | null;
  ilan_tarihi: string | null;
  ilk_gorulme: string;
  son_gorulme: string;
  gun: number;
  yeni: boolean;
  takip: boolean;
  ilgilenmiyorum: boolean;
  adil_deger: number | null;
  sapma_yuzde: number | null;
  arac_ilan_sayisi: number;
  ilgilenmeme_nedeni: string | null;
  satildi: boolean;
  kisisel_puan: number | null;
  uymayan: string[];
  hasar: HasarOzeti | null;
  hasar_ihlal: string[];
  /** Detay sayfası hiç taranmadı: açıklama ve boya/değişen bilgisi yok. */
  detay_eksik: boolean;
  /** Hasar satırının kapsamadığı riskler (kullanım geçmişi, çelişki, belge dayanağı...). */
  risk_rozetleri?: RiskRozeti[];
  risk_sinifi?: RiskSinifi;
};

export type RiskRozeti = { tur: string; metin: string; ton: "iyi" | "dikkat" | "kotu" | "notr"; aciklama: string | null };
export type RiskSinifi = "hasarsiz" | "boyali" | "degisenli" | "ticari" | "agir" | "bilinmiyor";
export type RiskKaynagi = "ekspertiz" | "tramer_gorseli" | "site" | "aciklama";
export type RiskGuveni = "yuksek" | "orta" | "dusuk" | "belirsiz";

/** Kaynak kaynak birleşik risk profili (backend app/risk.py). */
export type RiskProfili = {
  surum: number;
  sinif: Exclude<RiskSinifi, "ticari">;
  parcalar: Record<string, {
    durum: HasarDurumu | null; kaynaklar: Partial<Record<RiskKaynagi, HasarDurumu>>; dayanak: RiskKaynagi | null;
    guven: RiskGuveni; celiski: string | null;
  }>;
  bilinen_parca: number;
  belirsiz_hasar: { ad: string; durum: HasarDurumu; kaynak: RiskKaynagi }[];
  diger?: string[];
  tramer: { tutar: number | null; kaynaklar: Partial<Record<RiskKaynagi, number>>; dayanak: RiskKaynagi | null;
            guven: RiskGuveni; celiski: string | null };
  agir_hasar: { deger: boolean | null; kaynaklar: Partial<Record<RiskKaynagi, boolean>> };
  kullanim: { deger: string | null; alinti: string | null; kaynak: RiskKaynagi | null; guven: string };
  notlar: { tur: string; deger: unknown; alinti: string | null; ton: string | null }[];
  celiskiler: string[];
  kaynaklar: RiskKaynagi[];
  belirsiz: string[];
};

export type IlanListesi = { toplam: number; ogeler: IlanOzet[]; hasar_gizlenen: number };

export type Siralama = "yeni" | "fiyat_artan" | "fiyat_azalan" | "km" | "yil" | "dusus" | "firsat" | "kisisel";
export type IlanDurumu = "yeni" | "dusen" | "firsat";

export type IlanGuncelleme = { takip?: boolean; ilgilenmiyorum?: boolean; ilgilenmeme_nedeni?: string | null; notu?: string | null };

export const SIRALAMALAR: [Siralama, string][] = [
  ["yeni", "En yeni"],
  ["fiyat_artan", "Fiyat (artan)"],
  ["fiyat_azalan", "Fiyat (azalan)"],
  ["km", "Km (az)"],
  ["yil", "Yıl (yeni)"],
  ["dusus", "En çok düşen"],
  ["firsat", "Fırsat (piyasanın en altında)"],
  ["kisisel", "Bana uygun (kararlarıma göre)"],
];

export const NEDENLER: [string, string][] = [
  ["pahali", "Pahalı"], ["km_yuksek", "Km yüksek"], ["hasarli", "Hasarlı"], ["renk", "Rengi"],
  ["konum", "Konumu"], ["satici", "Satıcı tipi"], ["satilmis", "Aradım, satılmış"], ["diger", "Diğer"],
];

export const KAYNAKLAR: [string, string][] = [["arabam", "arabam.com"], ["sahibinden", "sahibinden.com"]];

export const YAKIT_ADLARI: Record<string, string> = {
  benzin: "Benzin", benzin_lpg: "Benzin+LPG", dizel: "Dizel", hibrit: "Hibrit", elektrik: "Elektrik",
};
export const VITES_ADLARI: Record<string, string> = { duz: "Düz", otomatik: "Otomatik", yari_otomatik: "Yarı otomatik" };
