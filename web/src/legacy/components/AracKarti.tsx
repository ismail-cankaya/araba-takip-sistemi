"use client";

import Link from "next/link";
import { useState } from "react";
import { api, type AracIlani, type IlanDetay, sayi, tarihSaat, tl } from "@/legacy/lib/api";

function Satir({ a, dugme }: { a: AracIlani; dugme: React.ReactNode }) {
  return (
    <li style={{ marginBottom: 8 }}>
      <Link href={`/ilanlar/${a.id}`}>{a.kaynak}</Link> · {tl(a.son_fiyat)} · {sayi(a.km)} km
      {a.renk && <> · {a.renk}</>}{a.il && <> · {a.il}</>}
      <div className="soluk" style={{ fontSize: 13 }}>
        {tarihSaat(a.ilk_gorulme)} – {tarihSaat(a.son_gorulme)} · <a href={a.url} target="_blank" rel="noreferrer">sitede aç ↗</a>
      </div>
      <div style={{ marginTop: 4 }}>{dugme}</div>
    </li>
  );
}

export default function AracKarti({ ilan, onDegisti }: { ilan: IlanDetay; onDegisti: (i: IlanDetay) => void }) {
  const [hata, setHata] = useState<string | null>(null);

  async function calistir(yol: string, init: RequestInit) {
    try {
      await api<IlanDetay>(yol, init);
      onDegisti(await api<IlanDetay>(`/api/ilanlar/${ilan.id}`));
      setHata(null);
    } catch (e) {
      setHata((e as Error).message);
    }
  }

  if (!ilan.ayni_arac.length && !ilan.olasi_ayni.length) return null;
  return (
    <div style={{ borderTop: "1px solid var(--cizgi)", paddingTop: 12 }}>
      {ilan.ayni_arac.length > 0 && (
        <>
          <h3 style={{ marginTop: 0 }}>Aynı aracın diğer ilanları</h3>
          <ul style={{ paddingLeft: 18 }}>
            {ilan.ayni_arac.map((a) => (
              <Satir key={a.id} a={a} dugme={
                <button onClick={() => calistir(`/api/ilanlar/${a.id}/arac`, { method: "DELETE" })}>Aynı araç değil</button>
              } />
            ))}
          </ul>
        </>
      )}
      {ilan.olasi_ayni.length > 0 && (
        <>
          <h3>Aynı araç olabilir</h3>
          <p className="soluk" style={{ fontSize: 13, marginTop: 0 }}>
            Yıl ve km yakın, diğer özellikler çelişmiyor. Fotoğraflara bakıp aynıysa birleştirin.
          </p>
          <ul style={{ paddingLeft: 18 }}>
            {ilan.olasi_ayni.map((a) => (
              <Satir key={a.id} a={a} dugme={
                <button onClick={() => calistir(`/api/ilanlar/${ilan.id}/ayni-arac`,
                  { method: "POST", body: JSON.stringify({ diger_id: a.id }) })}>Aynı araç</button>
              } />
            ))}
          </ul>
        </>
      )}
      {hata && <p className="hata">{hata}</p>}
    </div>
  );
}
