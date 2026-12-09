// Python API'nin tipleri ve çağrı yardımcıları.
// Tarayıcıda göreli "/api/..." (next.config rewrites → API), sunucuda API_URL kullanılır.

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
};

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

export type IlanDetay = IlanOzet & {
  notu: string | null;
  fiyat_gecmisi: { zaman: string; fiyat: number; ilan_id: number | null; kaynak: string | null }[];
  aramalar: { id: number; ad: string }[];
  ayni_arac: AracIlani[];
  olasi_ayni: AracIlani[];
  arac_gun: number | null;
  degerleme: { adil_deger: number; alt: number; ust: number; sapma_yuzde: number; orneklem: number; uyari: string | null } | null;
  degerleme_yetersiz: { orneklem: number; gereken: number } | null;
  aciklama: { durum: string; kaynak: string; alanlar: AciklamaAlanlari; hata: string | null; zaman: string } | null;
};

export type SoruListesi = { kural: string[]; ai: string[] | null; ai_kullanilabilir: boolean };

export type ModelSatiri = { marka: string | null; model: string | null; marka_anahtar: string; model_anahtar: string; adet: number };

export type PiyasaOzeti = {
  aktif_adet: number;
  medyan_fiyat: number | null;
  haftalik: { hafta: string; medyan: number; adet: number }[];
  egilim: { durum: "yetersiz" | "yatay" | "dusuyor" | "yukseliyor"; aylik_yuzde: number | null; adet_degisim: number | null; hafta_sayisi: number; yorum: string };
  kalkan_adet: number;
  ortalama_yayin_gun: number | null;
  dagilim: { ilan_id: number; yil: number | null; km: number | null; fiyat: number; sapma_yuzde: number | null }[];
};

export type IlanListesi = { toplam: number; ogeler: IlanOzet[] };

export type Yakalama = {
  id: number;
  arama_id: number;
  arama_adi: string;
  kaynak: string;
  sayfa_url: string;
  sayfa_no: number | null;
  site_toplam: number | null;
  okunan: number;
  yeni: number;
  fiyat_degisen: number;
  filtre_disi: number;
  atlanan: number;
  durum: string;
  hata_mesaji: string | null;
  zaman: string;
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

function taban(): string {
  if (typeof window !== "undefined") return "";
  return process.env.API_URL ?? "http://127.0.0.1:8000";
}

export async function api<T>(yol: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${taban()}${yol}`, {
    cache: "no-store",
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!r.ok) {
    let mesaj = r.statusText;
    try {
      const govde = await r.json();
      mesaj = typeof govde.detail === "string" ? govde.detail : JSON.stringify(govde.detail);
    } catch {}
    throw new Error(`${r.status}: ${mesaj}`);
  }
  return r.status === 204 ? (undefined as T) : r.json();
}

export const bosFiltreler = (): Filtreler => ({
  markalar: [], modeller: [], yil_min: null, yil_max: null, km_min: null, km_max: null,
  fiyat_min: null, fiyat_max: null, yakitlar: [], vitesler: [], kasalar: [], renkler: [],
  iller: [], satici_tipleri: [],
});

export const tl = (n: number | null | undefined) =>
  n == null ? "—" : `${n.toLocaleString("tr-TR")} ₺`;
export const sayi = (n: number | null | undefined) => (n == null ? "—" : n.toLocaleString("tr-TR"));
export const tarihSaat = (s: string | null) =>
  s ? new Date(s).toLocaleString("tr-TR", { timeZone: "Europe/Istanbul", dateStyle: "short", timeStyle: "short" }) : "—";

export const FILTRE_ADLARI: Record<string, string> = {
  iller: "İl", kasalar: "Kasa tipi", renkler: "Renk",
};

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

export type MaliyetKalemi = { anahtar: string; ad: string; tutar: number | null; aciklama: string };
export type MaliyetOzeti = {
  yillik_km: number; kalemler: MaliyetKalemi[]; yillik_toplam: number; aylik: number; km_basi: number; eksik: string[];
};
export type MaliyetAyarlari = {
  yillik_km: number;
  yakit_fiyatlari: { benzin: number; dizel: number; lpg: number };
  tuketim: { benzin: number; dizel: number; lpg: number; hibrit: number };
  lpg_benzin_orani: number; trafik_sigortasi: number; kasko_orani: number; bakim: number;
  yuksek_km_esigi: number; yuksek_km_ek_bakim: number; lpg_bakim: number; muayene: number;
  deger_kaybi_orani: number;
};

export type PazarlikOnerisi = {
  indirim_yuzde: number; acilis: number; hedef: number; vazgecme: number; gerekceler: string[];
};

export type SaticiSonucu =
  | { yeterli: false; orneklem: number; gereken: number }
  | {
      yeterli: true; orneklem: number; adil_deger: number; alt: number; ust: number; fiyat: number | null;
      sapma_yuzde: number; tahmini_gun: number | null; gun_orneklem: number; benzer_aktif: number; daha_ucuz_benzer: number;
    };

export type RaporSonucu = {
  id: number; tur: "tramer" | "ekspertiz"; yorumlar: string[]; kaynak: string; durum: string; zaman: string;
  alanlar: { toplam_tramer: number | null; km: number | null; parcalar: { parca: string; durum: string }[] };
};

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

export type AracIlani = {
  id: number; kaynak: string; url: string; model_adi: string | null; yil: number | null; km: number | null;
  renk: string | null; il: string | null; son_fiyat: number; ilk_gorulme: string; son_gorulme: string;
};

export const NEDENLER: [string, string][] = [
  ["pahali", "Pahalı"], ["km_yuksek", "Km yüksek"], ["hasarli", "Hasarlı"], ["renk", "Rengi"],
  ["konum", "Konumu"], ["satici", "Satıcı tipi"], ["satilmis", "Aradım, satılmış"], ["diger", "Diğer"],
];
export type Tercihler = {
  kurallar: { renkler: string[]; iller: string[]; satici_tipleri: string[]; km_ust: number | null; sapma_ust: number | null; hasarli: boolean };
  nedenler: Record<string, number>; takip_sayisi: number; red_sayisi: number; puan_hazir: boolean; gereken: number;
};

// --- Otomatik tarama ---

export type TaramaSitesi = "arabam" | "sahibinden";
export type TaramaModu = "hizli" | "detayli";
export type DetaySecimi = "yeni" | "fiyat_degisen" | "analizsiz" | "hepsi";

export type ProgramSatiri = { gunler: number[]; saat: string; mod: TaramaModu; siteler: TaramaSitesi[] };

export type AramaTaramaAyarlari = {
  azami_sayfa: number;
  azami_detay: number;
  detay_secimi: DetaySecimi[];
  erken_dur: boolean;
};

export const varsayilanTaramaAyarlari = (): AramaTaramaAyarlari => ({
  azami_sayfa: 3, azami_detay: 50, detay_secimi: ["yeni", "fiyat_degisen", "analizsiz"], erken_dur: true,
});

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

export type TaramaIsi = {
  id: number;
  arama_id: number | null;
  arama_adi: string | null;
  site: TaramaSitesi;
  mod: TaramaModu | "giris";
  tetikleyen: "program" | "elle" | "kacan";
  durum: "bekliyor" | "calisiyor" | "kullanici_bekleniyor" | "bitti" | "hata" | "atlandi" | "iptal";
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

export type SiteOturumu = {
  bilgiler_var: boolean;
  basarisiz: boolean;
  son_giris?: string;
  son_deneme?: string;
  giris_istendi?: string;
};

export const CANLI_GORUNUM = "http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale";
export const GUN_ADLARI = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
export const SITE_ADLARI: Record<string, string> = { arabam: "arabam.com", sahibinden: "sahibinden.com" };
export const MOD_ADLARI: Record<string, string> = { hizli: "Hızlı", detayli: "Detaylı", giris: "Giriş" };
export const TETIK_ADLARI: Record<string, string> = { program: "program", elle: "elle", kacan: "kaçan" };
export const DURUM_ADLARI: Record<string, string> = {
  bekliyor: "sırada", calisiyor: "çalışıyor", kullanici_bekleniyor: "sizi bekliyor", bitti: "bitti",
  hata: "hata", atlandi: "atlandı", iptal: "iptal",
};

/** Elle tarama: 409'da "yine de tara" gerekip gerekmediğini de döndürür. */
export async function taramaBaslat(arama_id: number, mod: TaramaModu, siteler: TaramaSitesi[], zorla = false):
  Promise<{ tamam: true } | { tamam: false; mesaj: string; zorla_gerekli: boolean }> {
  const r = await fetch("/api/taramalar", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ arama_id, mod, siteler, zorla }),
  });
  if (r.ok) return { tamam: true };
  let govde: { detail?: unknown; zorla_gerekli?: boolean } = {};
  try { govde = await r.json(); } catch {}
  return {
    tamam: false,
    mesaj: typeof govde.detail === "string" ? govde.detail : `${r.status}: ${r.statusText}`,
    zorla_gerekli: !!govde.zorla_gerekli,
  };
}
