export type MaliyetAyarlari = {
  yillik_km: number;
  yakit_fiyatlari: { benzin: number; dizel: number; lpg: number };
  tuketim: { benzin: number; dizel: number; lpg: number; hibrit: number };
  lpg_benzin_orani: number; trafik_sigortasi: number; kasko_orani: number; bakim: number;
  yuksek_km_esigi: number; yuksek_km_ek_bakim: number; lpg_bakim: number; muayene: number;
  deger_kaybi_orani: number;
};

export type MaliyetAlani = { yol: string; ad: string; birim: string; carpan?: number; adim?: number };

export const MALIYET_ALANLARI: { baslik: string; alanlar: MaliyetAlani[] }[] = [
  { baslik: "Kullanım", alanlar: [{ yol: "yillik_km", ad: "Yıllık km", birim: "km", adim: 1000 }] },
  {
    baslik: "Yakıt fiyatları",
    alanlar: [
      { yol: "yakit_fiyatlari.benzin", ad: "Benzin", birim: "₺/L", adim: 0.1 },
      { yol: "yakit_fiyatlari.dizel", ad: "Motorin", birim: "₺/L", adim: 0.1 },
      { yol: "yakit_fiyatlari.lpg", ad: "LPG", birim: "₺/L", adim: 0.1 },
    ],
  },
  {
    baslik: "Tüketim",
    alanlar: [
      { yol: "tuketim.benzin", ad: "Benzinli", birim: "L/100 km", adim: 0.1 },
      { yol: "tuketim.dizel", ad: "Dizel", birim: "L/100 km", adim: 0.1 },
      { yol: "tuketim.lpg", ad: "LPG'li (LPG ile)", birim: "L/100 km", adim: 0.1 },
      { yol: "tuketim.hibrit", ad: "Hibrit", birim: "L/100 km", adim: 0.1 },
      { yol: "lpg_benzin_orani", ad: "LPG'li araçta benzinle gidilen yol", birim: "%", carpan: 100, adim: 1 },
    ],
  },
  {
    baslik: "Sigorta, bakım, muayene",
    alanlar: [
      { yol: "trafik_sigortasi", ad: "Trafik sigortası", birim: "₺/yıl", adim: 500 },
      { yol: "kasko_orani", ad: "Kasko", birim: "araç değerinin %'si", carpan: 100, adim: 0.1 },
      { yol: "bakim", ad: "Periyodik bakım", birim: "₺/yıl", adim: 500 },
      { yol: "yuksek_km_esigi", ad: "Yüksek km eşiği", birim: "km", adim: 10000 },
      { yol: "yuksek_km_ek_bakim", ad: "Eşik üstü ek bakım", birim: "₺/yıl", adim: 500 },
      { yol: "lpg_bakim", ad: "LPG bakımı", birim: "₺/yıl", adim: 500 },
      { yol: "muayene", ad: "Muayene", birim: "₺/yıl", adim: 100 },
      { yol: "deger_kaybi_orani", ad: "Yıllık değer kaybı", birim: "araç değerinin %'si", carpan: 100, adim: 1 },
    ],
  },
];

export function alanDegeri(a: MaliyetAyarlari, f: MaliyetAlani): number {
  const v = f.yol.split(".").reduce<unknown>((o, k) => (o as Record<string, unknown>)[k], a) as number;
  return Math.round(v * (f.carpan ?? 1) * 100) / 100;
}

/** Değişen alanlardan PUT gövdesi: { yillik_km: 15000, yakit_fiyatlari: { lpg: 30 } }. */
export function degisiklikGovdesi(taslak: Record<string, string>): Record<string, unknown> {
  const g: Record<string, unknown> = {};
  for (const grup of MALIYET_ALANLARI) for (const f of grup.alanlar) {
    const ham = taslak[f.yol];
    if (ham === undefined || ham === "") continue;
    const d = Number(ham.replace(",", ".")) / (f.carpan ?? 1);
    if (Number.isNaN(d)) continue;
    const [ust, alt] = f.yol.split(".");
    if (alt) g[ust] = { ...(g[ust] as object | undefined), [alt]: d };
    else g[ust] = d;
  }
  return g;
}
