import type { AramaGirdi, Meta } from "./types";

const binlik = (n: number) => n.toLocaleString("tr-TR");

/** "Renault, Fiat, +2" */
export function liste(adlar: string[], en_cok = 3): string {
  if (adlar.length <= en_cok) return adlar.join(", ");
  return `${adlar.slice(0, en_cok).join(", ")}, +${adlar.length - en_cok}`;
}

function aralik(alt: number | null, ust: number | null, birim: (n: number) => string): string | null {
  if (alt != null && ust != null) return `${birim(alt)}–${birim(ust)}`;
  if (alt != null) return `en az ${birim(alt)}`;
  if (ust != null) return `en çok ${birim(ust)}`;
  return null;
}

const ad = (l: { anahtar: string; ad: string }[]) => (k: string) => l.find((x) => x.anahtar === k)?.ad ?? k;

export function temelOzeti(g: AramaGirdi): string {
  return [g.ad.trim() || "Adsız", g.aktif ? "aktif" : "pasif", g.bildirim ? "bildirim açık" : "bildirim kapalı"].join(" · ");
}

export function markaOzeti(g: AramaGirdi, meta: Meta): string {
  const f = g.filtreler;
  const markalar = f.markalar.map(ad(meta.markalar));
  const modeller = f.modeller.map((m) => {
    const [mk, md] = m.split("/");
    return `${ad(meta.markalar)(mk)} ${md}`;
  });
  const parcalar = [markalar.length ? liste(markalar) : null, modeller.length ? liste(modeller, 2) : null].filter(Boolean);
  return parcalar.length ? parcalar.join(" · ") : "Tüm markalar";
}

export function aralikOzeti(g: AramaGirdi): string {
  const f = g.filtreler;
  const parcalar = [
    aralik(f.fiyat_min, f.fiyat_max, (n) => `${binlik(n)} ₺`),
    aralik(f.yil_min, f.yil_max, String),
    aralik(f.km_min, f.km_max, (n) => `${binlik(n)} km`),
  ].filter(Boolean);
  return parcalar.length ? parcalar.join(" · ") : "Sınır yok";
}

export function ozellikOzeti(g: AramaGirdi, meta: Meta): string {
  const f = g.filtreler;
  const adlar = [
    ...f.yakitlar.map(ad(meta.yakitlar)), ...f.vitesler.map(ad(meta.vitesler)), ...f.kasalar, ...f.renkler,
    ...f.satici_tipleri.map(ad(meta.satici_tipleri)), ...f.iller.map(ad(meta.iller)),
  ];
  return adlar.length ? liste(adlar, 4) : "Hepsi";
}

export function taramaOzeti(g: AramaGirdi, saatMetni: string): string {
  const ta = g.tarama_ayarlari;
  const ilk = g.otomatik ? `Otomatik, ${g.program.length} program satırı` : `Elle; hatırlatma ${saatMetni.trim() || "yok"}`;
  return `${ilk} · ${ta.azami_sayfa} sayfa, en çok ${ta.azami_detay} detay`;
}
