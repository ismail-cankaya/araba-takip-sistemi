"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  CartesianGrid, Line, LineChart, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";
import { api, type ModelSatiri, type PiyasaOzeti, tl } from "@/legacy/lib/api";

const EKSEN = { fontSize: 12, fill: "#5b6475" };
const binTL = (v: number) => v.toLocaleString("tr-TR");

export default function PiyasaSayfasi({ baslangic }: { baslangic: string }) {
  const router = useRouter();
  const [modeller, setModeller] = useState<ModelSatiri[] | null>(null);
  const [secili, setSecili] = useState(baslangic);
  const [ozet, setOzet] = useState<{ anahtar: string; veri: PiyasaOzeti } | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  useEffect(() => {
    api<ModelSatiri[]>("/api/piyasa/modeller").then(setModeller).catch((e) => setHata(e.message));
  }, []);

  const etkin = secili || (modeller?.[0] ? `${modeller[0].marka_anahtar}/${modeller[0].model_anahtar}` : "");

  useEffect(() => {
    if (!etkin) return;
    let iptal = false;
    const [marka_anahtar, model_anahtar] = etkin.split("/");
    api<PiyasaOzeti>(`/api/piyasa?${new URLSearchParams({ marka_anahtar, model_anahtar })}`)
      .then((veri) => { if (!iptal) setOzet({ anahtar: etkin, veri }); })
      .catch((e) => { if (!iptal) setHata(e.message); });
    return () => { iptal = true; };
  }, [etkin]);

  function sec(deger: string) {
    setSecili(deger);
    router.replace(`/piyasa?model=${encodeURIComponent(deger)}`);
  }

  if (hata) return <p className="hata">{hata}</p>;
  if (!modeller) return <p className="soluk">Yükleniyor…</p>;
  if (!modeller.length) return <><h1>Piyasa</h1><p className="soluk">Henüz kayıtlı ilan yok.</p></>;
  const p = ozet?.anahtar === etkin ? ozet.veri : null;

  return (
    <>
      <h1>Piyasa</h1>
      <div className="arac-cubugu">
        <label>Model
          <select value={etkin} onChange={(e) => sec(e.target.value)}>
            {modeller.map((m) => (
              <option key={`${m.marka_anahtar}/${m.model_anahtar}`} value={`${m.marka_anahtar}/${m.model_anahtar}`}>
                {m.marka} {m.model} ({m.adet})
              </option>
            ))}
          </select>
        </label>
      </div>
      {!p ? <p className="soluk">Yükleniyor…</p> : (
        <>
          <div className="kutucuklar">
            <div className="kart kutucuk"><div className="etiket-adi">Yayındaki ilan</div><div className="deger">{p.aktif_adet}</div></div>
            <div className="kart kutucuk"><div className="etiket-adi">Medyan ilan fiyatı</div><div className="deger">{tl(p.medyan_fiyat)}</div></div>
            <div className="kart kutucuk"><div className="etiket-adi">Muhtemelen kalkan</div><div className="deger">{p.kalkan_adet}</div></div>
            <div className="kart kutucuk"><div className="etiket-adi">Ort. yayında kalma</div><div className="deger">{p.ortalama_yayin_gun != null ? `${p.ortalama_yayin_gun} gün` : "—"}</div></div>
          </div>
          <div className="kart" style={{ marginBottom: 16 }}>
            <h2 style={{ marginTop: 0 }}>Ne zaman almalı?</h2>
            <p style={{ margin: 0 }}>
              {p.egilim.aylik_yuzde != null && (
                <b>{p.egilim.durum === "dusuyor" ? "↘ " : p.egilim.durum === "yukseliyor" ? "↗ " : "→ "}
                  {p.egilim.aylik_yuzde > 0 ? "+" : ""}{p.egilim.aylik_yuzde.toLocaleString("tr-TR")}% / ay · </b>
              )}
              {p.egilim.yorum}
            </p>
            <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>
              Son {Math.max(p.egilim.hafta_sayisi, 1)} haftanın medyan ilan fiyatına göre. Mevsimsel etkiler için en az bir yıllık veri gerekir;
              tek bir haftadaki az sayıda ilan eğilimi yanıltabilir.
            </p>
          </div>
          <div className="kart">
            <h2 style={{ marginTop: 0 }}>Haftalık medyan ilan fiyatı</h2>
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer>
                <LineChart data={p.haftalik} margin={{ top: 10, right: 16, bottom: 0, left: 8 }}>
                  <CartesianGrid stroke="#e3e7ee" vertical={false} />
                  <XAxis dataKey="hafta" tick={EKSEN}
                    tickFormatter={(h: string) => new Date(h).toLocaleDateString("tr-TR", { day: "2-digit", month: "short" })} />
                  <YAxis width={80} tick={EKSEN} tickFormatter={binTL}
                    domain={[(d: number) => Math.floor((d * 0.97) / 1000) * 1000, (d: number) => Math.ceil((d * 1.03) / 1000) * 1000]} />
                  <Tooltip formatter={(v, _a, o) => [`${binTL(Number(v))} ₺ (${o.payload.adet} ilan)`, "Medyan"]}
                    labelFormatter={(h) => `${new Date(String(h)).toLocaleDateString("tr-TR")} haftası`} />
                  <Line type="monotone" dataKey="medyan" stroke="#1f6feb" strokeWidth={2} dot={{ r: 3 }} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="kart" style={{ marginTop: 16 }}>
            <h2 style={{ marginTop: 0 }}>Yıl ve fiyat (yayındaki ilanlar, tıklayınca ilan açılır)</h2>
            <div style={{ width: "100%", height: 300 }}>
              <ResponsiveContainer>
                <ScatterChart margin={{ top: 10, right: 16, bottom: 0, left: 8 }}>
                  <CartesianGrid stroke="#e3e7ee" />
                  <XAxis dataKey="yil" type="number" domain={["dataMin - 1", "dataMax + 1"]} tick={EKSEN} allowDecimals={false} name="Yıl" />
                  <YAxis dataKey="fiyat" type="number" width={80} tick={EKSEN} tickFormatter={binTL} name="Fiyat" />
                  <Tooltip formatter={(v, ad) => (ad === "Fiyat" ? `${binTL(Number(v))} ₺` : String(v))} />
                  <Scatter data={p.dagilim.filter((d) => d.yil != null)} fill="#1f6feb" isAnimationActive={false}
                    onClick={(n) => { const id = (n as unknown as { payload?: { ilan_id?: number } }).payload?.ilan_id; if (id) router.push(`/ilanlar/${id}`); }}
                    style={{ cursor: "pointer" }} />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </div>
          <p className="soluk" style={{ fontSize: 12 }}>
            Fiyatlar ilan fiyatıdır, satış fiyatı değildir. Sayfalar elle kaydedildiği için &quot;muhtemelen kalkan&quot;
            ve yayında kalma süresi tahmindir: 14 gündür görülmeyen ilan kalkmış sayılır.
          </p>
        </>
      )}
    </>
  );
}
