import { KAYNAKLAR, SIRALAMALAR, type IlanDurumu, type Siralama } from "./types";

export type IlanFiltresi = {
  arama_id: number | null;
  durum: IlanDurumu | null;
  sadece_takip: boolean;
  kaynak: string | null;
  siralama: Siralama;
  q: string;
  ilgilenmiyorum_gizle: boolean;
  hasar_gizle: boolean;
  marka_anahtar: string | null;
  model_anahtar: string | null;
  yil: number | null;
  /** "Tüm ilanlar" seçildi: marka ızgarası yerine liste gösterilir (adreste `liste=1`; API'ye gitmez). */
  liste: boolean;
};

export const VARSAYILAN_FILTRE: IlanFiltresi = {
  arama_id: null, durum: null, sadece_takip: false, kaynak: null, siralama: "yeni", q: "", ilgilenmiyorum_gizle: true,
  hasar_gizle: true, marka_anahtar: null, model_anahtar: null, yil: null, liste: false,
};

const DURUMLAR: IlanDurumu[] = ["yeni", "dusen", "firsat"];

/** URL parametrelerinden filtre; geçersiz değer varsayılana düşer. */
export function filtreyiOku(p: URLSearchParams): IlanFiltresi {
  const arama = Number(p.get("arama_id"));
  const durum = p.get("durum") as IlanDurumu;
  const siralama = p.get("siralama") as Siralama;
  const kaynak = p.get("kaynak");
  const yil = Number(p.get("yil"));
  return {
    arama_id: Number.isInteger(arama) && arama > 0 ? arama : null,
    durum: DURUMLAR.includes(durum) ? durum : null,
    sadece_takip: p.get("sadece_takip") === "true",
    kaynak: KAYNAKLAR.some(([k]) => k === kaynak) ? kaynak : null,
    siralama: SIRALAMALAR.some(([k]) => k === siralama) ? siralama : "yeni",
    q: p.get("q") ?? "",
    ilgilenmiyorum_gizle: p.get("ilgilenmiyorum_gizle") !== "false",
    hasar_gizle: p.get("hasar_gizle") !== "false",
    // adreste `marka` / `model`; eski bağlantılardaki `marka_anahtar` / `model_anahtar` da okunur
    marka_anahtar: p.get("marka") || p.get("marka_anahtar") || null,
    model_anahtar: p.get("model") || p.get("model_anahtar") || null,
    yil: p.get("yil") && Number.isInteger(yil) && yil > 1900 ? yil : null,
    liste: p.get("liste") === "1",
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
  if (!f.hasar_gizle) p.set("hasar_gizle", "false");
  if (f.marka_anahtar) p.set("marka", f.marka_anahtar);
  if (f.model_anahtar) p.set("model", f.model_anahtar);
  if (f.yil != null) p.set("yil", String(f.yil));
  if (f.liste && !f.marka_anahtar) p.set("liste", "1");  // marka seçiliyse zaten liste görünür
  return p.toString();
}

/** Python API'ye giden sorgu. */
export function apiSorgusu(f: IlanFiltresi, sayfa: number, adet: number): string {
  const p = new URLSearchParams(filtreyiYaz({ ...f, q: f.q.trim(), marka_anahtar: null, model_anahtar: null, liste: false }));
  if (f.marka_anahtar) p.set("marka_anahtar", f.marka_anahtar);  // API adları adres adlarından farklı
  if (f.model_anahtar) p.set("model_anahtar", f.model_anahtar);
  p.set("ilgilenmiyorum_gizle", String(f.ilgilenmiyorum_gizle));
  p.set("hasar_gizle", String(f.hasar_gizle));
  p.set("sayfa", String(sayfa));
  p.set("adet", String(adet));
  return p.toString();
}
