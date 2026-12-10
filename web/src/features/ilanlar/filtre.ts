import { KAYNAKLAR, SIRALAMALAR, type IlanDurumu, type Siralama } from "./types";

export type IlanFiltresi = {
  arama_id: number | null;
  durum: IlanDurumu | null;
  sadece_takip: boolean;
  kaynak: string | null;
  siralama: Siralama;
  q: string;
  ilgilenmiyorum_gizle: boolean;
};

export const VARSAYILAN_FILTRE: IlanFiltresi = {
  arama_id: null, durum: null, sadece_takip: false, kaynak: null, siralama: "yeni", q: "", ilgilenmiyorum_gizle: true,
};

const DURUMLAR: IlanDurumu[] = ["yeni", "dusen", "firsat"];

/** URL parametrelerinden filtre; geçersiz değer varsayılana düşer. */
export function filtreyiOku(p: URLSearchParams): IlanFiltresi {
  const arama = Number(p.get("arama_id"));
  const durum = p.get("durum") as IlanDurumu;
  const siralama = p.get("siralama") as Siralama;
  const kaynak = p.get("kaynak");
  return {
    arama_id: Number.isInteger(arama) && arama > 0 ? arama : null,
    durum: DURUMLAR.includes(durum) ? durum : null,
    sadece_takip: p.get("sadece_takip") === "true",
    kaynak: KAYNAKLAR.some(([k]) => k === kaynak) ? kaynak : null,
    siralama: SIRALAMALAR.some(([k]) => k === siralama) ? siralama : "yeni",
    q: p.get("q") ?? "",
    ilgilenmiyorum_gizle: p.get("ilgilenmiyorum_gizle") !== "false",
  };
}

/** Filtreyi URL sorgusuna yazar; varsayılan değerler yazılmaz. */
export function filtreyiYaz(f: IlanFiltresi): string {
  const p = new URLSearchParams();
  if (f.arama_id != null) p.set("arama_id", String(f.arama_id));
  if (f.durum) p.set("durum", f.durum);
  if (f.sadece_takip) p.set("sadece_takip", "true");
  if (f.kaynak) p.set("kaynak", f.kaynak);
  if (f.siralama !== "yeni") p.set("siralama", f.siralama);
  if (f.q) p.set("q", f.q);
  if (!f.ilgilenmiyorum_gizle) p.set("ilgilenmiyorum_gizle", "false");
  return p.toString();
}

/** Python API'ye giden sorgu. */
export function apiSorgusu(f: IlanFiltresi, sayfa: number, adet: number): string {
  const p = new URLSearchParams(filtreyiYaz({ ...f, q: f.q.trim() }));
  p.set("ilgilenmiyorum_gizle", String(f.ilgilenmiyorum_gizle));
  p.set("sayfa", String(sayfa));
  p.set("adet", String(adet));
  return p.toString();
}

/** İlan detayı yolu; `liste` (filtre sorgusu) detayda önceki/sonraki ilanı bulmak için taşınır. */
export function detayYolu(id: number, liste = ""): string {
  return liste ? `/ilanlar/${id}?${liste}` : `/ilanlar/${id}`;
}
