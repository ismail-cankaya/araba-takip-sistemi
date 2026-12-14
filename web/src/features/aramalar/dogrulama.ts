import { ApiHatasi } from "@/shared/api/istemci";
import type { AramaGirdi } from "./types";

export type FormBolumu = "temel" | "marka" | "aralik" | "ozellik" | "tarama";
/** Alan → hata metni. Anahtar: "ad", "yil", "km", "fiyat", "saatler", "program", "azami_sayfa", "azami_detay",
 * "linkler", "ozel" ya da sunucunun bildirdiği başka bir alan. */
export type Hatalar = Record<string, string>;

const SAAT = /^([01]\d|2[0-3]):[0-5]\d$/;

/** Alan hangi bölümde. */
export function alaninBolumu(alan: string): FormBolumu {
  if (["ad", "aktif", "bildirim"].includes(alan)) return "temel";
  if (["markalar", "modeller"].includes(alan)) return "marka";
  if (/^(yil|km|fiyat)/.test(alan)) return "aralik";
  if (["yakitlar", "vitesler", "kasalar", "renkler", "iller", "satici_tipleri"].includes(alan)) return "ozellik";
  return "tarama";
}

export const saatleriAyir = (metin: string) => metin.split(/[,\s]+/).map((s) => s.trim()).filter(Boolean);

function aralik(h: Hatalar, alan: string, ad: string, alt: number | null, ust: number | null) {
  if ((alt != null && alt < 0) || (ust != null && ust < 0)) h[alan] = `${ad} negatif olamaz.`;
  else if (alt != null && ust != null && alt > ust) h[alan] = `${ad}: en az, en çoktan büyük olamaz.`;
}

/** Göndermeden önce denetim; sunucu da aynı kuralları uygular. */
export function dogrula(g: AramaGirdi, saatMetni: string): Hatalar {
  const h: Hatalar = {};
  if (!g.ad.trim()) h.ad = "Aramaya bir ad verin.";
  const f = g.filtreler;
  aralik(h, "yil", "Yıl", f.yil_min, f.yil_max);
  aralik(h, "km", "Km", f.km_min, f.km_max);
  aralik(h, "fiyat", "Fiyat", f.fiyat_min, f.fiyat_max);
  if (!g.otomatik) {
    const yanlis = saatleriAyir(saatMetni).filter((s) => !SAAT.test(s));
    if (yanlis.length) h.saatler = `Geçersiz saat: ${yanlis.join(", ")} (SS:DD, ör. 09:00).`;
  }
  const ta = g.tarama_ayarlari;
  if (!Number.isInteger(ta.azami_sayfa) || ta.azami_sayfa < 1 || ta.azami_sayfa > 20) h.azami_sayfa = "1 ile 20 arasında olmalı.";
  if (!Number.isInteger(ta.azami_detay) || ta.azami_detay < 0) h.azami_detay = "0 ya da daha büyük bir tam sayı olmalı.";
  if (g.otomatik) {
    if (g.program.length === 0) h.program = "Otomatik tarama için en az bir program satırı ekleyin.";
    else if (g.program.some((p) => p.gunler.length === 0 || p.siteler.length === 0 || !SAAT.test(p.saat))) {
      h.program = "Her program satırında en az bir gün, bir site ve geçerli bir saat olmalı.";
    }
  }
  return h;
}

type DogrulamaHatasi = { loc?: (string | number)[]; msg?: string };

/** FastAPI 422 ayrıntısını alanlara dağıtır; tanınmayan hata null döner (genel hata kutusunda kalır). */
export function sunucuHatalari(hata: unknown): Hatalar | null {
  if (!(hata instanceof ApiHatasi) || hata.durum !== 422) return null;
  const detail = (hata.govde as { detail?: unknown } | null)?.detail;
  if (!Array.isArray(detail)) return null;
  const h: Hatalar = {};
  for (const d of detail as DogrulamaHatasi[]) {
    const yol = (d.loc ?? []).filter((p): p is string => typeof p === "string" && p !== "body");
    if (!yol.length) continue;
    // filtreler.yil_min → yil; tarama_ayarlari.ozel.gunluk_sayfa → ozel; program.0.saat → program
    const ilk = yol[0] === "filtreler" ? (yol[1] ?? "filtreler") : yol[0] === "tarama_ayarlari" ? (yol[1] ?? "tarama") : yol[0];
    const alan = ilk.replace(/_(min|max)$/, "");
    h[alan] ??= (d.msg ?? "geçersiz").replace(/^Value error, /, "");
  }
  return Object.keys(h).length ? h : null;
}
