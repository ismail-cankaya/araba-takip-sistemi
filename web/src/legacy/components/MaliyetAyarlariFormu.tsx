"use client";

import { useEffect, useState } from "react";
import { api, type MaliyetAyarlari } from "@/legacy/lib/api";

type Alan = { yol: string; ad: string; birim: string; carpan?: number; adim?: number };

const ALANLAR: { baslik: string; alanlar: Alan[] }[] = [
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

function oku(a: MaliyetAyarlari, yol: string): number {
  return yol.split(".").reduce<unknown>((o, k) => (o as Record<string, unknown>)[k], a) as number;
}

function govde(yol: string, deger: number): Record<string, unknown> {
  const [ust, alt] = yol.split(".");
  return alt ? { [ust]: { [alt]: deger } } : { [ust]: deger };
}

export default function MaliyetAyarlariFormu() {
  const [a, setA] = useState<MaliyetAyarlari | null>(null);
  const [taslak, setTaslak] = useState<Record<string, string>>({});
  const [durum, setDurum] = useState<string | null>(null);

  useEffect(() => {
    api<MaliyetAyarlari>("/api/maliyet/ayarlar").then(setA).catch((e) => setDurum(e.message));
  }, []);

  async function kaydet() {
    if (!a) return;
    let birlesik: Record<string, Record<string, unknown> | unknown> = {};
    for (const g of ALANLAR) for (const f of g.alanlar) {
      const ham = taslak[f.yol];
      if (ham === undefined || ham === "") continue;
      const d = Number(ham.replace(",", ".")) / (f.carpan ?? 1);
      if (Number.isNaN(d)) continue;
      const p = govde(f.yol, d);
      for (const [k, v] of Object.entries(p)) {
        birlesik = { ...birlesik, [k]: typeof v === "object" ? { ...(birlesik[k] as object), ...(v as object) } : v };
      }
    }
    try {
      setA(await api<MaliyetAyarlari>("/api/maliyet/ayarlar", { method: "PUT", body: JSON.stringify(birlesik) }));
      setTaslak({});
      setDurum("Kaydedildi.");
    } catch (e) {
      setDurum((e as Error).message);
    }
  }

  if (!a) return <p className="soluk">{durum ?? "Yükleniyor…"}</p>;
  return (
    <>
      {ALANLAR.map((g) => (
        <div className="kart" key={g.baslik} style={{ marginBottom: 16 }}>
          <h2 style={{ marginTop: 0 }}>{g.baslik}</h2>
          <dl className="ozellikler">
            {g.alanlar.map((f) => {
              const v = Math.round(oku(a, f.yol) * (f.carpan ?? 1) * 100) / 100;
              return [
                <dt key={`${f.yol}-a`}>{f.ad}</dt>,
                <dd key={`${f.yol}-d`}>
                  <input type="number" step={f.adim} style={{ width: 120 }} value={taslak[f.yol] ?? String(v)}
                    onChange={(e) => setTaslak({ ...taslak, [f.yol]: e.target.value })} /> <span className="soluk">{f.birim}</span>
                </dd>,
              ];
            })}
          </dl>
        </div>
      ))}
      <button onClick={kaydet}>Kaydet</button> {durum && <span className="soluk">{durum}</span>}
      <p className="soluk" style={{ fontSize: 12 }}>
        Varsayılan yakıt fiyatları İstanbul, 6 Aralık 2026. MTV 2026 tarifesinden (Seri No: 58 MTV Genel Tebliği) otomatik hesaplanır.
      </p>
    </>
  );
}
