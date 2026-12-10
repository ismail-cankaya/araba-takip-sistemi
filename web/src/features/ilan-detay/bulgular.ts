import { tl } from "@/shared/lib/bicim";
import type { AciklamaAlanlari } from "./types";

export type Bulgu = { ton: "iyi" | "dikkat" | "bilgi"; baslik: string; ayrinti?: string };

function parcalar(liste: string[] | null, ad: string, bos: string, belirsiz: string): Bulgu {
  if (liste == null) return { ton: "bilgi", baslik: belirsiz };
  if (liste.length === 0) return { ton: "iyi", baslik: bos };
  return { ton: "dikkat", baslik: `${liste.length} parça ${ad}`, ayrinti: liste.join(", ") };
}

/** Açıklama analizinden okunur bulgular; dikkat edilecekler önce. */
export function bulgulariCikar(a: AciklamaAlanlari): Bulgu[] {
  const b: Bulgu[] = [];
  if (a.agir_hasar) b.push({ ton: "dikkat", baslik: "Ağır hasar kaydı var" });
  if (a.tramer_tutari) b.push({ ton: "dikkat", baslik: `Tramer ${tl(a.tramer_tutari)}` });
  else if (a.hasar_kaydi === true) b.push({ ton: "dikkat", baslik: "Hasar kaydı var", ayrinti: "Tutar belirtilmemiş" });
  else if (a.hasar_kaydi === false) b.push({ ton: "iyi", baslik: "Hasar kaydı yok" });
  else b.push({ ton: "bilgi", baslik: "Hasar kaydı belirtilmemiş" });
  b.push(parcalar(a.degisen_parcalar, "değişen", "Değişen parça yok", "Değişen parça belirtilmemiş"));
  b.push(parcalar(a.boyali_parcalar, "boyalı", "Boyalı parça yok", "Boya durumu belirtilmemiş"));
  if (a.lokal_boyali_parcalar?.length) {
    b.push({ ton: "dikkat", baslik: `${a.lokal_boyali_parcalar.length} parça lokal boyalı`, ayrinti: a.lokal_boyali_parcalar.join(", ") });
  }
  if (a.ekspertiz_var) b.push({ ton: "iyi", baslik: "Ekspertiz raporu var" });
  if (a.takas) b.push({ ton: "bilgi", baslik: "Takas olur" });
  if (a.acil) b.push({ ton: "bilgi", baslik: "Acil satılık" });
  if (a.pazarlik) b.push({ ton: "bilgi", baslik: "Pazarlık payı var" });
  for (const s of a.sinyaller ?? []) b.push({ ton: "bilgi", baslik: s });
  const sira = { dikkat: 0, iyi: 1, bilgi: 2 };
  return b.sort((x, y) => sira[x.ton] - sira[y.ton]);
}

/** Liste fotoğrafının (240×180) büyük sürümü; arabam.com CDN'inde 800×600 var. */
export function buyukFoto(url: string | null): string | null {
  return url ? url.replace(/240x180/g, "800x600") : null;
}
