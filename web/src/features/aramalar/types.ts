import type { HasarTercihi } from "@/shared/lib/hasar";
import type { TaramaModu, TaramaSitesi } from "@/features/taramalar";

export type Secenek = { anahtar: string; ad: string };

export type Filtreler = {
  markalar: string[];
  modeller: string[];
  yil_min: number | null;
  yil_max: number | null;
  km_min: number | null;
  km_max: number | null;
  fiyat_min: number | null;
  fiyat_max: number | null;
  yakitlar: string[];
  vitesler: string[];
  kasalar: string[];
  renkler: string[];
  iller: string[];
  satici_tipleri: string[];
};

export type ProgramSatiri = { gunler: number[]; saat: string; mod: TaramaModu; siteler: TaramaSitesi[] };
export type DetaySecimi = "yeni" | "fiyat_degisen" | "analizsiz" | "hepsi";
export type AramaTaramaAyarlari = { azami_sayfa: number; azami_detay: number; detay_secimi: DetaySecimi[]; erken_dur: boolean };

export type AramaGirdi = {
  ad: string;
  filtreler: Filtreler;
  linkler: { arabam_ozel: string[]; sahibinden: string[] };
  saatler: string[];
  bildirim: boolean;
  aktif: boolean;
  otomatik: boolean;
  program: ProgramSatiri[];
  tarama_ayarlari: AramaTaramaAyarlari;
};

export type Arama = AramaGirdi & {
  id: number;
  arabam_linkleri: string[];
  yerel_filtreler: string[];
  son_kayit: string | null;
  ilan_sayisi: number;
};

export type Meta = {
  yakitlar: Secenek[];
  vitesler: Secenek[];
  satici_tipleri: Secenek[];
  kasalar: string[];
  renkler: string[];
  iller: Secenek[];
  markalar: Secenek[];
  modeller: Record<string, Secenek[]>;
};

export type Onizleme = { arabam_linkleri: string[]; yerel_filtreler: string[] };
export type SerbestSonuc = {
  filtreler: Filtreler; cevrilemeyen: string[]; kaynak: string;
  /** "boyasız", "tramer 20 bin altı" gibi istekler: filtre değil, hasar tercihine önerilir. */
  hasar_onerisi: Partial<HasarTercihi> | null; hasar_aciklamalari: string[];
};

export const bosFiltreler = (): Filtreler => ({
  markalar: [], modeller: [], yil_min: null, yil_max: null, km_min: null, km_max: null,
  fiyat_min: null, fiyat_max: null, yakitlar: [], vitesler: [], kasalar: [], renkler: [], iller: [], satici_tipleri: [],
});

export const varsayilanTaramaAyarlari = (): AramaTaramaAyarlari => ({
  azami_sayfa: 3, azami_detay: 50, detay_secimi: ["yeni", "fiyat_degisen", "analizsiz"], erken_dur: true,
});

export const FILTRE_ADLARI: Record<string, string> = { iller: "İl", kasalar: "Kasa tipi", renkler: "Renk" };

export const DETAY_SECIMLERI: [DetaySecimi, string][] = [
  ["yeni", "Yeni ilanlar"], ["fiyat_degisen", "Fiyatı değişenler"], ["analizsiz", "Hiç analiz edilmemişler"], ["hepsi", "Hepsi"],
];

/** Python tarafındaki normalize.anahtar ile aynı kural. */
export function anahtar(s: string): string {
  const tr: Record<string, string> = { ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u", â: "a", î: "i", û: "u" };
  return s
    .replace(/İ/g, "i").replace(/I/g, "i")
    .toLowerCase()
    .replace(/[çğıöşüâîû]/g, (h) => tr[h] ?? h)
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}
