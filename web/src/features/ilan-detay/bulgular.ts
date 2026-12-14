import { tl } from "@/shared/lib/bicim";
import type { AciklamaAlanlari, AlintiliBulgu } from "./types";

/** Konu: alıntılı bulgu aynı konuyu anlatıyorsa alanlardan gelen özet satırı gösterilmez. */
type Konu = "agir_hasar" | "hasar_kaydi" | "degisen" | "boyali" | "lokal" | "ekspertiz";
export type Bulgu = {
  ton: "iyi" | "dikkat" | "bilgi";
  baslik: string;
  ayrinti?: string;
  alinti?: string;
  yontem?: "kural" | "model";
  konu?: Konu;
};

function parcalar(liste: string[] | null, ad: string, bos: string, belirsiz: string, konu: Konu): Bulgu {
  if (liste == null) return { ton: "bilgi", baslik: belirsiz, konu };
  if (liste.length === 0) return { ton: "iyi", baslik: bos, konu };
  return { ton: "dikkat", baslik: `${liste.length} parça ${ad}`, ayrinti: liste.join(", "), konu };
}

/** Açıklama analizinden okunur bulgular; dikkat edilecekler önce. */
export function bulgulariCikar(a: AciklamaAlanlari): Bulgu[] {
  return alanBulgulari(a).map((x) => { const y = { ...x }; delete y.konu; return y; });
}

function alanBulgulari(a: AciklamaAlanlari): Bulgu[] {
  const b: Bulgu[] = [];
  if (a.agir_hasar) b.push({ ton: "dikkat", baslik: "Ağır hasar kaydı var", konu: "agir_hasar" });
  const hk = "hasar_kaydi" as const;
  if (a.tramer_tutari) b.push({ ton: "dikkat", baslik: `Tramer ${tl(a.tramer_tutari)}`, konu: hk });
  else if (a.hasar_kaydi === true) b.push({ ton: "dikkat", baslik: "Hasar kaydı var", ayrinti: "Tutar belirtilmemiş", konu: hk });
  else if (a.hasar_kaydi === false) b.push({ ton: "iyi", baslik: "Hasar kaydı yok", konu: hk });
  else b.push({ ton: "bilgi", baslik: "Hasar kaydı belirtilmemiş", konu: hk });
  b.push(parcalar(a.degisen_parcalar, "değişen", "Değişen parça yok", "Değişen parça belirtilmemiş", "degisen"));
  b.push(parcalar(a.boyali_parcalar, "boyalı", "Boyalı parça yok", "Boya durumu belirtilmemiş", "boyali"));
  if (a.lokal_boyali_parcalar?.length) {
    b.push({ ton: "dikkat", baslik: `${a.lokal_boyali_parcalar.length} parça lokal boyalı`,
             ayrinti: a.lokal_boyali_parcalar.join(", "), konu: "lokal" });
  }
  if (a.ekspertiz_var) b.push({ ton: "iyi", baslik: "Ekspertiz raporu var", konu: "ekspertiz" });
  if (a.takas) b.push({ ton: "bilgi", baslik: "Takas olur" });
  if (a.acil) b.push({ ton: "bilgi", baslik: "Acil satılık" });
  if (a.pazarlik) b.push({ ton: "bilgi", baslik: "Pazarlık payı var" });
  for (const s of a.sinyaller ?? []) b.push({ ton: "bilgi", baslik: s });
  const sira = { dikkat: 0, iyi: 1, bilgi: 2 };
  return b.sort((x, y) => sira[x.ton] - sira[y.ton]);
}

const DURUM: Record<string, string> = { degisen: "Değişen", boyali: "Boyalı", lokal_boyali: "Lokal boyalı" };
const DURUM_KONU: Record<string, Konu> = { degisen: "degisen", boyali: "boyali", lokal_boyali: "lokal" };
const SABIT: Record<string, Record<string, string>> = {
  genel_beyan: { hatasiz: "Hatasız beyanı", boyasiz: "Boyasız beyanı", degisensiz: "Değişensiz beyanı" },
  kullanim: {
    taksi: "Taksi olarak kullanılmış", ticari: "Ticari kullanım geçmişi", kiralik: "Kiralık (rent a car) geçmişi",
    hususi: "Taksi, ticari ya da kiralık olmadığı belirtilmiş",
  },
  airbag: { acmis: "Airbag açmış", orijinal: "Airbag'ler orijinal beyanı" },
  motor: { islem: "Motorda işlem var", sorunsuz: "Motor sorunsuz beyanı" },
  sanzuman: { islem: "Şanzımanda işlem var", sorunsuz: "Şanzıman sorunsuz beyanı" },
  km: { supheli: "Kilometre şüpheli", orijinal: "Kilometre orijinal beyanı" },
  ekspertiz: { fotograflarda: "Ekspertiz raporu fotoğraflarda" },
};

function alintiliBaslik(b: AlintiliBulgu): { baslik: string; konu?: Konu[] } | null {
  const d = b.deger as Record<string, unknown> | string | number | boolean | null;
  switch (b.tur) {
    case "tramer": return { baslik: `Tramer ${tl(Number(d))}`, konu: ["hasar_kaydi"] };
    case "hasar_kaydi": return d === false ? { baslik: "Hasar kaydı yok", konu: ["hasar_kaydi"] } : null;
    case "agir_hasar":
      return { baslik: d ? "Ağır hasar kaydı var" : "Ağır hasar kaydı yok", konu: ["agir_hasar"] };
    case "parca": {
      const p = d as { parca: string; durum: string };
      return { baslik: `${DURUM[p.durum] ?? p.durum}: ${p.parca}`, konu: [DURUM_KONU[p.durum]] };
    }
    case "parca_sayisi": {
      const p = d as { adet: number; durum: string };
      return { baslik: `${p.adet} parça ${(DURUM[p.durum] ?? p.durum).toLocaleLowerCase("tr")}`, konu: [DURUM_KONU[p.durum]] };
    }
    case "genel_beyan": {
      const konu: Konu[] = d === "hatasiz" ? ["degisen", "boyali"] : d === "boyasiz" ? ["boyali"] : ["degisen"];
      return { baslik: SABIT.genel_beyan[String(d)] ?? String(d), konu };
    }
    default: {
      const baslik = SABIT[b.tur]?.[String(d)];
      if (!baslik) return null;
      return { baslik, konu: b.tur === "ekspertiz" ? ["ekspertiz"] : undefined };
    }
  }
}

/**
 * Açıklama bulguları: önce metinden alıntılı bulgular, sonra alanlardan gelen ve alıntılılarla aynı konuyu
 * anlatmayan özet satırları ("Boya durumu belirtilmemiş", "Takas olur"...). Dikkat edilecekler önce.
 */
export function aciklamaBulgulari(alanlar: AciklamaAlanlari, alintili: AlintiliBulgu[] = []): Bulgu[] {
  const b: Bulgu[] = [];
  const kapsanan = new Set<Konu>();
  for (const x of alintili) {
    const s = alintiliBaslik(x);
    if (!s) continue;
    s.konu?.forEach((k) => kapsanan.add(k));
    b.push({ ton: x.ton, baslik: s.baslik, alinti: x.alinti, yontem: x.yontem });
  }
  for (const { konu, ...x } of alanBulgulari(alanlar)) if (!konu || !kapsanan.has(konu)) b.push(x);
  const sira = { dikkat: 0, iyi: 1, bilgi: 2 };
  return b.sort((x, y) => sira[x.ton] - sira[y.ton]);
}

/** Liste fotoğrafının (240×180) büyük sürümü; arabam.com CDN'inde 800×600 var. */
export function buyukFoto(url: string | null): string | null {
  return url ? url.replace(/240x180/g, "800x600") : null;
}
