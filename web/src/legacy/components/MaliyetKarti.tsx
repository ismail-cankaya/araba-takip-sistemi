"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type MaliyetOzeti, tl } from "@/legacy/lib/api";

export default function MaliyetKarti({ id }: { id: number }) {
  const [km, setKm] = useState<string>("");
  const [m, setM] = useState<MaliyetOzeti | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  useEffect(() => {
    const n = Number(km);
    const sorgu = km && n >= 1000 ? `?yillik_km=${n}` : "";
    const t = setTimeout(() => {
      api<MaliyetOzeti>(`/api/ilanlar/${id}/maliyet${sorgu}`).then((r) => { setM(r); setHata(null); })
        .catch((e) => setHata(e.message));
    }, 300);
    return () => clearTimeout(t);
  }, [id, km]);

  return (
    <div className="kart" style={{ marginTop: 16 }}>
      <h2 style={{ marginTop: 0 }}>Yıllık sahip olma maliyeti</h2>
      {hata && <p className="hata">{hata}</p>}
      {m && (
        <>
          <label style={{ display: "inline-flex", gap: 8, alignItems: "center", marginBottom: 10 }}>
            Yılda
            <input type="number" min={1000} step={1000} style={{ width: 110 }}
              placeholder={String(m.yillik_km)} value={km} onChange={(e) => setKm(e.target.value)} />
            km
          </label>
          <table>
            <tbody>
              {m.kalemler.map((k) => (
                <tr key={k.anahtar}>
                  <td>{k.ad}<div className="soluk" style={{ fontSize: 12 }}>{k.aciklama}</div></td>
                  <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>{k.tutar == null ? "bilinmiyor" : tl(k.tutar)}</td>
                </tr>
              ))}
              <tr>
                <td><b>Toplam</b></td>
                <td style={{ textAlign: "right", whiteSpace: "nowrap" }}><b>{tl(m.yillik_toplam)}</b></td>
              </tr>
            </tbody>
          </table>
          <p style={{ margin: "10px 0 0" }}>
            Ayda <b>{tl(m.aylik)}</b> · km başı <b>{m.km_basi.toLocaleString("tr-TR")} ₺</b>
            {m.eksik.length > 0 && <span className="soluk"> (hesaba katılmayan: {m.eksik.join(", ")})</span>}
          </p>
          <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>
            Sigorta, kasko ve bakım tahminidir; kendi teklifinizle <Link href="/maliyet">maliyet ayarlarından</Link> güncelleyin.
            2018 ve sonrası araçlarda MTV en düşük değer dilimiyle hesaplanır, gerçek tutar daha yüksek olabilir.
          </p>
        </>
      )}
    </div>
  );
}
