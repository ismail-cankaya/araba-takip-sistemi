"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import FiyatGrafigi from "@/legacy/components/FiyatGrafigi";
import AracKarti from "@/legacy/components/AracKarti";
import { AciklamaKarti, PiyasaKarti, SorularKarti } from "@/legacy/components/IlanAnalizi";
import MaliyetKarti from "@/legacy/components/MaliyetKarti";
import PazarlikKarti from "@/legacy/components/PazarlikKarti";
import RaporKarti from "@/legacy/components/RaporKarti";
import { api, type IlanDetay, NEDENLER, sayi, tarihSaat, tl } from "@/legacy/lib/api";

const ADLAR: Record<string, string> = {
  benzin: "Benzin", benzin_lpg: "Benzin + LPG", dizel: "Dizel", hibrit: "Hibrit", elektrik: "Elektrik",
  duz: "Düz", otomatik: "Otomatik", yari_otomatik: "Yarı otomatik",
  sahibinden: "Sahibinden", galeri: "Galeri", yetkili_bayi: "Yetkili bayi",
};
const ad = (k: string | null) => (k ? ADLAR[k] ?? k : "—");

export default function IlanDetaySayfasi({ id }: { id: string }) {
  const [ilan, setIlan] = useState<IlanDetay | null>(null);
  const [not, setNot] = useState("");
  const [durum, setDurum] = useState<string | null>(null);
  const [neden, setNeden] = useState("");

  useEffect(() => {
    api<IlanDetay>(`/api/ilanlar/${id}`)
      .then((i) => { setIlan(i); setNot(i.notu ?? ""); })
      .catch((e) => setDurum(e.message));
  }, [id]);

  async function guncelle(govde: object, mesaj?: string) {
    const i = await api<IlanDetay>(`/api/ilanlar/${id}`, { method: "PATCH", body: JSON.stringify(govde) });
    setIlan(i);
    if (mesaj) setDurum(mesaj);
  }

  if (!ilan) return <p className={durum ? "hata" : "soluk"}>{durum ?? "Yükleniyor…"}</p>;

  return (
    <>
      <p><Link href="/ilanlar">‹ İlanlar</Link></p>
      <h1>
        {ilan.model_adi}
        {ilan.dusus_yuzde != null && ilan.dusus_yuzde > 0 && <span className="rozet dusus">↓%{ilan.dusus_yuzde.toLocaleString("tr-TR")}</span>}
      </h1>
      <div className="iki-sutun">
        <div>
          <div className="kart">
            <h2 style={{ marginTop: 0 }}>Fiyat geçmişi</h2>
            {ilan.arac_ilan_sayisi > 1 && (
              <p className="soluk" style={{ marginTop: 0 }}>Bu aracın {ilan.arac_ilan_sayisi} ilanının birleşik geçmişi.</p>
            )}
            <FiyatGrafigi noktalar={ilan.fiyat_gecmisi} sonGorulme={ilan.son_gorulme} />
            <table style={{ marginTop: 12 }}>
              <thead><tr><th>Zaman</th>{ilan.arac_ilan_sayisi > 1 && <th>İlan</th>}<th className="sayi">Fiyat</th></tr></thead>
              <tbody>
                {ilan.fiyat_gecmisi.map((f, n) => (
                  <tr key={n}>
                    <td>{tarihSaat(f.zaman)}</td>
                    {ilan.arac_ilan_sayisi > 1 && <td>{f.ilan_id === ilan.id ? "bu ilan" : f.kaynak}</td>}
                    <td className="sayi">{tl(f.fiyat)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PiyasaKarti ilan={ilan} />
          <PazarlikKarti id={ilan.id} />
          <AciklamaKarti ilan={ilan} />
          <RaporKarti id={ilan.id} />
          <SorularKarti id={ilan.id} />
          <MaliyetKarti id={ilan.id} />
          <div className="kart" style={{ marginTop: 16 }}>
            <h2 style={{ marginTop: 0 }}>Notum</h2>
            <textarea value={not} onChange={(e) => setNot(e.target.value)} placeholder="ör. aradım, tramer 12.000 TL" />
            <button className="ana" style={{ marginTop: 8 }} onClick={() => guncelle({ notu: not }, "Not kaydedildi")}>Notu kaydet</button>
            {durum && <span className="tamam" style={{ marginLeft: 10 }}>{durum}</span>}
          </div>
        </div>
        <div className="kart">
          {ilan.resim_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={ilan.resim_url} alt="" referrerPolicy="no-referrer" style={{ width: "100%", borderRadius: 8, marginBottom: 12 }}
              onError={(e) => { e.currentTarget.style.display = "none"; }} />
          )}
          <div style={{ fontSize: 22, fontWeight: 700 }}>{tl(ilan.son_fiyat)}</div>
          {ilan.ilk_fiyat !== ilan.son_fiyat && <div className="soluk">İlk görülen: {tl(ilan.ilk_fiyat)}</div>}
          <dl className="ozellikler">
            <dt>Marka / model</dt><dd>{[ilan.marka, ilan.model, ilan.seri].filter(Boolean).join(" ")}</dd>
            <dt>Yıl</dt><dd>{ilan.yil ?? "—"}</dd>
            <dt>Km</dt><dd>{sayi(ilan.km)}</dd>
            <dt>Yakıt</dt><dd>{ad(ilan.yakit)}</dd>
            <dt>Vites</dt><dd>{ad(ilan.vites)}</dd>
            <dt>Renk</dt><dd>{ilan.renk ?? "—"}</dd>
            <dt>Konum</dt><dd>{[ilan.il, ilan.ilce].filter(Boolean).join(" / ") || "—"}</dd>
            <dt>Satıcı</dt><dd>{ad(ilan.satici_tipi)}</dd>
            <dt>Kaynak</dt><dd>{ilan.kaynak} · #{ilan.kaynak_ilan_no}</dd>
            <dt>İlan tarihi</dt><dd>{ilan.ilan_tarihi ?? "—"}</dd>
            <dt>İlk görülme</dt><dd>{tarihSaat(ilan.ilk_gorulme)} ({ilan.gun} gün)</dd>
            {ilan.arac_ilan_sayisi > 1 && <><dt>Araç ilk görülme</dt><dd>{ilan.arac_gun} gün önce (önceki ilanlarıyla)</dd></>}
            <dt>Son görülme</dt><dd>{tarihSaat(ilan.son_gorulme)}</dd>
            <dt>Aramalar</dt><dd>{ilan.aramalar.map((a) => a.ad).join(", ") || "—"}</dd>
          </dl>
          <p><a className="dugme ana" href={ilan.url} target="_blank" rel="noreferrer">İlanı sitede aç ↗</a></p>
          <p style={{ display: "flex", gap: 8 }}>
            <button onClick={() => guncelle({ takip: !ilan.takip })}>{ilan.takip ? "★ Takipte" : "☆ Takip et"}</button>
            {ilan.ilgilenmiyorum && (
              <button onClick={() => guncelle({ ilgilenmiyorum: false })}>↺ İlgilenmiyorum&apos;u kaldır</button>
            )}
          </p>
          {!ilan.ilgilenmiyorum && (
            <p style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <select value={neden} onChange={(e) => setNeden(e.target.value)} aria-label="Neden">
                <option value="">Neden? (isteğe bağlı)</option>
                {NEDENLER.map(([k, ad]) => <option key={k} value={k}>{ad}</option>)}
              </select>
              <button onClick={() => guncelle(neden ? { ilgilenmiyorum: true, ilgilenmeme_nedeni: neden } : { ilgilenmiyorum: true })}>
                ✕ İlgilenmiyorum
              </button>
            </p>
          )}
          {ilan.ilgilenmiyorum && ilan.ilgilenmeme_nedeni && (
            <p className="soluk">Neden: {NEDENLER.find(([k]) => k === ilan.ilgilenmeme_nedeni)?.[1]}</p>
          )}
          {ilan.satildi && <p className="soluk">Satıldı olarak işaretli (satıcı modunda kullanılır).</p>}
          <AracKarti ilan={ilan} onDegisti={setIlan} />
        </div>
      </div>
    </>
  );
}
