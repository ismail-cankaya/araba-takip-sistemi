"use client";

import { useEffect, useState } from "react";
import PiyasaRozeti from "@/legacy/components/PiyasaRozeti";
import { api, type ModelSatiri, type SaticiSonucu, tl } from "@/legacy/lib/api";

export default function SaticiSayfasi() {
  const [modeller, setModeller] = useState<ModelSatiri[]>([]);
  const [model, setModel] = useState("");
  const [yil, setYil] = useState("");
  const [km, setKm] = useState("");
  const [vites, setVites] = useState("duz");
  const [fiyat, setFiyat] = useState("");
  const [s, setS] = useState<SaticiSonucu | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  useEffect(() => {
    api<ModelSatiri[]>("/api/piyasa/modeller").then((m) => {
      setModeller(m);
      if (m.length) setModel(`${m[0].marka_anahtar}/${m[0].model_anahtar}`);
    }).catch((e) => setHata(e.message));
  }, []);

  async function hesapla(e: React.FormEvent) {
    e.preventDefault();
    const [marka_anahtar, model_anahtar] = model.split("/");
    try {
      setS(await api<SaticiSonucu>("/api/satici", {
        method: "POST",
        body: JSON.stringify({ marka_anahtar, model_anahtar, yil: Number(yil), km: Number(km), vites,
          fiyat: fiyat ? Number(fiyat) : null }),
      }));
      setHata(null);
    } catch (err) {
      setHata((err as Error).message);
    }
  }

  return (
    <>
      <h1>Aracımı satarsam</h1>
      <p className="soluk">Kendi aracınızın özelliklerini girin; aynı modelin kayıtlı ilanlarıyla karşılaştırılır.</p>
      <form className="kart" onSubmit={hesapla} style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "end" }}>
        <label>Model<br />
          <select value={model} onChange={(e) => setModel(e.target.value)} required>
            {modeller.map((m) => (
              <option key={`${m.marka_anahtar}/${m.model_anahtar}`} value={`${m.marka_anahtar}/${m.model_anahtar}`}>
                {m.marka} {m.model} ({m.adet})
              </option>
            ))}
          </select>
        </label>
        <label>Yıl<br /><input type="number" min={1980} max={2100} value={yil} onChange={(e) => setYil(e.target.value)} required style={{ width: 90 }} /></label>
        <label>Km<br /><input type="number" min={0} step={1000} value={km} onChange={(e) => setKm(e.target.value)} required style={{ width: 120 }} /></label>
        <label>Vites<br />
          <select value={vites} onChange={(e) => setVites(e.target.value)}>
            <option value="duz">Düz</option><option value="otomatik">Otomatik</option><option value="yari_otomatik">Yarı otomatik</option>
          </select>
        </label>
        <label>Düşündüğüm fiyat (isteğe bağlı)<br /><input type="number" min={0} step={1000} value={fiyat} onChange={(e) => setFiyat(e.target.value)} style={{ width: 140 }} /></label>
        <button type="submit" disabled={!modeller.length}>Hesapla</button>
      </form>
      {!modeller.length && !hata && <p className="soluk">Henüz kayıtlı ilan yok.</p>}
      {hata && <p className="hata">{hata}</p>}
      {s && !s.yeterli && (
        <p className="kart" style={{ marginTop: 16 }}>
          Yetersiz veri: bu model için son 60 günde {s.orneklem} ilan var, en az {s.gereken} gerekiyor.
        </p>
      )}
      {s && s.yeterli && (
        <div className="kart" style={{ marginTop: 16 }}>
          <dl className="ozellikler">
            <dt>Tahmini piyasa değeri</dt><dd><b>{tl(s.adil_deger)}</b></dd>
            <dt>Olağan aralık</dt><dd>{tl(s.alt)} – {tl(s.ust)}</dd>
            {s.fiyat && <><dt>Sizin fiyatınız</dt><dd>{tl(s.fiyat)} <PiyasaRozeti sapma={s.sapma_yuzde} /></dd></>}
            <dt>Tahmini yayında kalma</dt>
            <dd>{s.tahmini_gun == null
              ? "Henüz tahmin yok (yeterince kalkmış ilan birikmedi)"
              : `yaklaşık ${s.tahmini_gun} gün (benzer fiyatlı ${s.gun_orneklem} kalkmış ilana göre)`}</dd>
            <dt>Benzer ilanlar</dt>
            <dd>Yayında ±1 yıl, ±30.000 km {s.benzer_aktif} ilan; {s.daha_ucuz_benzer} tanesi {s.fiyat ? "sizin fiyatınızdan" : "bu değerden"} ucuz</dd>
          </dl>
          <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>
            {s.orneklem} ilandan hesaplandı. İlan fiyatları satış fiyatı değildir. &quot;Kalktı&quot; 14 gündür görülmeyen ilan demektir,
            satıldığı kesin değildir.
          </p>
        </div>
      )}
    </>
  );
}
