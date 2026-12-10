import { GUN_ADLARI, MOD_ADLARI, SITE_ADLARI, YAKIT_ADLARI_KISA } from "./sabitler";
import type { Arama, ProgramSatiri } from "./types";
import { sayi } from "@/shared/lib/bicim";

export function gunMetni(g: number[]): string {
  const s = [...g].sort((a, b) => a - b);
  if (s.length === 7) return "her gün";
  if (s.join() === "0,1,2,3,4") return "hafta içi";
  if (s.join() === "5,6") return "hafta sonu";
  return s.map((x) => GUN_ADLARI[x]).join(", ");
}

const satirMetni = (p: ProgramSatiri) =>
  `${gunMetni(p.gunler)} ${p.saat} ${MOD_ADLARI[p.mod].toLocaleLowerCase("tr-TR")} (${p.siteler.map((s) => SITE_ADLARI[s]).join(", ")})`;

/** "hafta içi 09:00 hızlı (arabam.com) · …" */
export function programOzeti(program: ProgramSatiri[]): string {
  return program.length ? program.map(satirMetni).join(" · ") : "program yok";
}

/** Aramanın filtrelerinin tek satırlık özeti. */
export function filtreOzeti(a: Pick<Arama, "filtreler">): string {
  const f = a.filtreler;
  const p: string[] = [];
  const aralik = (ad: string, alt: number | null, ust: number | null, birim = "", bicim: (n: number) => string = sayi) => {
    if (alt != null || ust != null) p.push(`${ad} ${alt != null ? bicim(alt) : ""}–${ust != null ? bicim(ust) : ""}${birim}`);
  };
  if (f.modeller.length) p.push(f.modeller.map((m) => m.replace("/", " ")).join(", "));
  else if (f.markalar.length) p.push(f.markalar.join(", "));
  aralik("yıl", f.yil_min, f.yil_max, "", String);
  aralik("km", f.km_min, f.km_max);
  aralik("fiyat", f.fiyat_min, f.fiyat_max, " ₺");
  if (f.yakitlar.length) p.push(f.yakitlar.map((y) => YAKIT_ADLARI_KISA[y] ?? y).join("/"));
  if (f.iller.length) p.push(`${f.iller.length} il`);
  return p.join(" · ") || "Filtre yok";
}
