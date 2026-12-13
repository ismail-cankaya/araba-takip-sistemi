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
/** Genel tarama ayarlarının bu aramaya özel hâli: null (ya da siteler'de olmayan site) genel ayarı kullanır. */
export type AramaOzelAyarlari = {
  siteler: Partial<Record<TaramaSitesi, boolean>>;
  sayfa_bekleme: [number, number] | null;
  detay_bekleme: [number, number] | null;
  en_az_aralik_saat: number | null;
  gunluk_sayfa: number | null;
  gunluk_detay: number | null;
  sessiz_baslangic: string | null;
  sessiz_bitis: string | null;
  kullanici_bekleme_dk: number | null;
};
export type AramaTaramaAyarlari = {
  azami_sayfa: number; azami_detay: number; detay_secimi: DetaySecimi[]; erken_dur: boolean; ozel: AramaOzelAyarlari;
};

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

export const bosOzelAyarlar = (): AramaOzelAyarlari => ({
  siteler: {}, sayfa_bekleme: null, detay_bekleme: null, en_az_aralik_saat: null, gunluk_sayfa: null, gunluk_detay: null,
  sessiz_baslangic: null, sessiz_bitis: null, kullanici_bekleme_dk: null,
});

/** Bir sonuç sayfasındaki ilan (arabam ve sahibinden pagingSize=50); en çok detay = sayfa × bu. */
export const SAYFA_BASINA_ILAN = 50;

export const varsayilanTaramaAyarlari = (): AramaTaramaAyarlari => ({
  azami_sayfa: 3, azami_detay: 3 * SAYFA_BASINA_ILAN, detay_secimi: ["yeni", "fiyat_degisen", "analizsiz"], erken_dur: true, ozel: bosOzelAyarlar(),
});

/** Genelden farklı ayarlanmış alan sayısı. */
export function ozelAyarSayisi(o: AramaOzelAyarlari): number {
  const { siteler, ...digerleri } = o;
  const dolu = Object.entries(digerleri).filter(([k, v]) => k !== "sessiz_bitis" && v !== null).length;
  return Object.keys(siteler).length + dolu;
}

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
