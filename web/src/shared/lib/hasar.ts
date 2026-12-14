/** Boya / değişen / tramer özeti: API'nin birleşik `hasar` nesnesinden kısa metin parçaları. */

export type HasarDurumu = "orijinal" | "lokal" | "boyali" | "degisen";

export type HasarOzeti = {
  parcalar: Partial<Record<string, HasarDurumu>>;
  diger: string[];
  tramer: number | null;
  agir_hasar: boolean | null;
  cakismalar: string[];
  kaynaklar: string[];
  boyasiz: boolean;
  degisensiz: boolean;
};

/** Standart 13 parça, API ile aynı sırada. */
export const PARCALAR: [string, string][] = [
  ["on_tampon", "Ön tampon"], ["kaput", "Kaput"], ["tavan", "Tavan"], ["bagaj", "Bagaj"], ["arka_tampon", "Arka tampon"],
  ["sol_on_camurluk", "Sol ön çamurluk"], ["sol_on_kapi", "Sol ön kapı"], ["sol_arka_kapi", "Sol arka kapı"],
  ["sol_arka_camurluk", "Sol arka çamurluk"], ["sag_on_camurluk", "Sağ ön çamurluk"], ["sag_on_kapi", "Sağ ön kapı"],
  ["sag_arka_kapi", "Sağ arka kapı"], ["sag_arka_camurluk", "Sağ arka çamurluk"],
];
export const PARCA_ADI: Record<string, string> = Object.fromEntries(PARCALAR);
export const DURUM_ADI: Record<HasarDurumu, string> = {
  orijinal: "orijinal", lokal: "lokal boyalı", boyali: "boyalı", degisen: "değişen",
};
export const KAYNAK_ADI: Record<string, string> = {
  site: "site", aciklama: "açıklama", ekspertiz: "ekspertiz görseli", tramer_gorseli: "tramer görseli",
};

export type HasarParcasi = { metin: string; kirmizi: boolean; uyari?: boolean };
export type HasarOzetMetni = { ton: "yok" | "temiz" | "var"; parcalar: HasarParcasi[] };

const ondalik = (n: number) => n.toLocaleString("tr-TR", { maximumFractionDigits: 2 });

export function tramerMetni(tl: number): string {
  if (tl >= 1_000_000) return `${ondalik(tl / 1_000_000)} milyon TL`;
  if (tl >= 1000) return `${ondalik(tl / 1000)} bin TL`;
  return `${tl} TL`;
}

/** Durumdaki parçalar, standart sırayla. */
export function durumdakiler(h: HasarOzeti, durum: HasarDurumu): string[] {
  return PARCALAR.filter(([k]) => h.parcalar[k] === durum).map(([k]) => k);
}

export function hasarOzetMetni(h: HasarOzeti | null, ihlal: string[]): HasarOzetMetni {
  if (!h) return { ton: "yok", parcalar: [{ metin: "Hasar bilgisi yok", kirmizi: false }] };
  const tramerVar = h.tramer != null && h.tramer > 0;
  const belirsiz = h.diger.length > 0 || h.cakismalar.length > 0;
  if (h.boyasiz && h.degisensiz && !h.agir_hasar && !tramerVar && !belirsiz) {
    return { ton: "temiz", parcalar: [{ metin: "Boyasız, değişensiz", kirmizi: false }] };
  }
  const p: HasarParcasi[] = [];
  if (h.agir_hasar) p.push({ metin: "Ağır hasar", kirmizi: ihlal.includes("agir_hasar") });
  for (const [k, ad] of PARCALAR) {
    const d = h.parcalar[k];
    if (ihlal.includes(k) && d) p.push({ metin: `${ad} ${DURUM_ADI[d]}`, kirmizi: true });
  }
  const degisen = durumdakiler(h, "degisen").length;
  const boyali = durumdakiler(h, "boyali").length;
  const lokal = durumdakiler(h, "lokal").length;
  if (degisen) p.push({ metin: `${degisen} değişen`, kirmizi: ihlal.includes("degisen_sayisi") });
  else if (h.degisensiz) p.push({ metin: "değişensiz", kirmizi: false });
  if (boyali) p.push({ metin: `${boyali} boyalı`, kirmizi: ihlal.includes("boyali_sayisi") });
  if (lokal) p.push({ metin: `${lokal} lokal`, kirmizi: false });
  if (!boyali && !lokal && h.boyasiz) p.push({ metin: "boyasız", kirmizi: false });
  if (tramerVar) p.push({ metin: `${tramerMetni(h.tramer!)} tramer`, kirmizi: ihlal.includes("tramer") });
  if (h.diger.length) p.push({ metin: `${h.diger.length} diğer`, kirmizi: false });
  if (h.cakismalar.length) p.push({ metin: "site ≠ açıklama", kirmizi: false, uyari: true });
  if (p.length === 0) return { ton: "yok", parcalar: [{ metin: "Boya/değişen belirtilmemiş", kirmizi: false }] };
  return { ton: "var", parcalar: p };
}

export type ParcaKurali = "farketmez" | "degisen" | "boya";
export type HasarTercihi = {
  parcalar: Partial<Record<string, ParcaKurali>>;
  en_cok_degisen: number | null;
  en_cok_boyali: number | null;
  tramer_ust: number | null;
  agir_hasar: boolean;
  eylem: "isaretle" | "gizle";
};

/** Cümleyle aramadan gelen öneriyi tercihin üstüne yazar; parçalar birleşir, ağır hasar kuralı kapatılmaz. */
export function hasarTercihineEkle(mevcut: HasarTercihi, oneri: Partial<HasarTercihi>): HasarTercihi {
  return {
    ...mevcut, ...oneri,
    parcalar: { ...mevcut.parcalar, ...oneri.parcalar },
    agir_hasar: mevcut.agir_hasar || !!oneri.agir_hasar,
    eylem: mevcut.eylem,
  };
}
