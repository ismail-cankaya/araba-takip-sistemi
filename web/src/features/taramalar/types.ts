export type TaramaSitesi = "arabam" | "sahibinden";
export type TaramaModu = "hizli" | "detayli";
export type TaramaDurumu = "bekliyor" | "calisiyor" | "kullanici_bekleniyor" | "bitti" | "hata" | "atlandi" | "iptal";

export type TaramaIsi = {
  id: number;
  arama_id: number | null;
  arama_adi: string | null;
  site: TaramaSitesi;
  mod: TaramaModu | "eksik" | "giris";
  tetikleyen: "program" | "elle" | "kacan";
  durum: TaramaDurumu;
  sebep: string | null;
  ilerleme: string | null;
  devam_istendi: boolean;
  iptal_istendi: boolean;
  planlanan: string;
  baslangic: string | null;
  bitis: string | null;
  sayfa_sayisi: number;
  ilan_okunan: number;
  yeni: number;
  fiyat_degisen: number;
  detay_acilan: number;
  analiz_edilen: number;
  aciklama_okunamayan: number;
};

export type GenelTaramaAyarlari = {
  siteler: Record<string, boolean>;
  sayfa_bekleme: [number, number];
  detay_bekleme: [number, number];
  en_az_aralik_saat: number;
  gunluk_sayfa: number;
  gunluk_detay: number;
  sessiz_baslangic: string;
  sessiz_bitis: string;
  kullanici_bekleme_dk: number;
};

export type SiteOturumu = {
  bilgiler_var: boolean;
  basarisiz: boolean;
  son_giris?: string;
  son_deneme?: string;
  giris_istendi?: string;
};

export const AKTIF_DURUMLAR: TaramaDurumu[] = ["bekliyor", "calisiyor", "kullanici_bekleniyor"];
/** Tarayıcının canlı görünümü (noVNC, port 6080), arayüzün açıldığı makine adıyla: telefondan da açılır. */
export const canliGorunumAdresi = (makine: string) =>
  `http://${makine || "127.0.0.1"}:6080/vnc.html?autoconnect=1&resize=scale`;
export const GUN_ADLARI = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
export const SITE_ADLARI: Record<string, string> = { arabam: "arabam.com", sahibinden: "sahibinden.com" };
export const MOD_ADLARI: Record<string, string> = { hizli: "Hızlı", detayli: "Detaylı", eksik: "Eksik detay", giris: "Giriş" };
export const TETIK_ADLARI: Record<string, string> = { program: "program", elle: "elle", kacan: "kaçan" };
export const DURUM_ADLARI: Record<string, string> = {
  bekliyor: "sırada", calisiyor: "çalışıyor", kullanici_bekleniyor: "sizi bekliyor", bitti: "bitti",
  hata: "hata", atlandi: "atlandı", iptal: "iptal",
};

/** "sayfa 2/3" → 0,67; bilinmiyorsa null. */
export function ilerlemeOrani(ilerleme: string | null): number | null {
  const m = ilerleme?.match(/(\d+)\s*\/\s*(\d+)/);
  if (!m || Number(m[2]) === 0) return null;
  return Math.min(1, Number(m[1]) / Number(m[2]));
}

/** Arama + site başına yayındaki, detayı hiç taranmamış ilan sayısı. */
export type EksikDetaySatiri = { arama_id: number; arama_adi: string; site: TaramaSitesi; adet: number };

/** Otomatik analiz kuyruğu: bekleyen fotoğraf, eski sürümlü açıklama ve risk profili sayıları. */
export interface AnalizKuyrugu {
  fotograf_ilan: number;
  fotograf: number;
  aciklama: number;
  risk: number;
  calisiyor: boolean;
  otomatik: boolean;
  son_calisma: {
    baslangic: string; bitis?: string; risk: number; aciklama: number; fotograf_ilan: number; fotograf: number;
    durdu: string | null;
  } | null;
}
