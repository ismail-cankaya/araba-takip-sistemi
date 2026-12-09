"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api, CANLI_GORUNUM, DURUM_ADLARI, MOD_ADLARI, sayi, SITE_ADLARI, tarihSaat, type TaramaIsi, TETIK_ADLARI,
} from "@/legacy/lib/api";

const AKTIF = ["bekliyor", "calisiyor", "kullanici_bekleniyor"];

function Sayilar({ i }: { i: TaramaIsi }) {
  if (i.mod === "giris") return <span className="soluk">—</span>;
  return (
    <span>
      {i.sayfa_sayisi} sayfa · {sayi(i.ilan_okunan)} ilan · {i.yeni} yeni · {i.fiyat_degisen} fiyat değişen
      {i.mod === "detayli" && <> · {i.analiz_edilen}/{i.detay_acilan} açıklama</>}
    </span>
  );
}

export default function TaramaListesi() {
  const [isler, setIsler] = useState<TaramaIsi[] | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  const yenile = useCallback(() => {
    api<TaramaIsi[]>("/api/taramalar?adet=100").then((x) => { setIsler(x); setHata(null); })
      .catch((e) => setHata((e as Error).message));
  }, []);

  useEffect(() => {
    yenile();
    const t = setInterval(yenile, 5000);
    return () => clearInterval(t);
  }, [yenile]);

  async function islem(id: number, ad: "iptal" | "devam") {
    try {
      await api(`/api/taramalar/${id}/${ad}`, { method: "POST" });
    } catch (e) {
      setHata((e as Error).message);
    }
    yenile();
  }

  if (!isler) return <p className={hata ? "hata" : "soluk"}>{hata ?? "Yükleniyor…"}</p>;
  const aktif = isler.filter((i) => AKTIF.includes(i.durum)).sort((a, b) => a.planlanan.localeCompare(b.planlanan));
  const gecmis = isler.filter((i) => !AKTIF.includes(i.durum));

  return (
    <>
      {hata && <p className="hata">{hata}</p>}
      <div style={{ display: "grid", gap: 12, marginBottom: 20 }}>
        {aktif.length === 0 && <div className="kart soluk">Şu an çalışan ya da sırada bekleyen tarama yok.</div>}
        {aktif.map((i) => (
          <div key={i.id} className={`kart is-karti ${i.durum}`}>
            <div className="arac-cubugu" style={{ justifyContent: "space-between", marginBottom: 6 }}>
              <strong>
                {i.arama_adi ?? "sahibinden girişi"} · {SITE_ADLARI[i.site]} · {MOD_ADLARI[i.mod]}
                <span className={`rozet durum-${i.durum}`}>{DURUM_ADLARI[i.durum]}</span>
              </strong>
              <span className="soluk">{TETIK_ADLARI[i.tetikleyen]} · {tarihSaat(i.planlanan)}</span>
            </div>
            {i.durum === "calisiyor" && <div>{i.ilerleme ?? "Başlıyor…"} · <Sayilar i={i} /></div>}
            {i.durum === "kullanici_bekleniyor" && (
              <div className="uyari-kutu">
                <b>{i.sebep}</b>
                <div>Canlı görünümü açın, sayfadaki doğrulamayı ya da girişi kendiniz tamamlayın, sonra <b>Devam</b>’a basın.</div>
              </div>
            )}
            <div className="arac-cubugu" style={{ marginTop: 10, marginBottom: 0 }}>
              {i.durum === "kullanici_bekleniyor" && (
                <>
                  <a className="dugme ana" href={CANLI_GORUNUM} target="_blank" rel="noreferrer">Canlı görünümü aç ↗</a>
                  <button type="button" onClick={() => islem(i.id, "devam")} disabled={i.devam_istendi}>Devam</button>
                </>
              )}
              {i.durum === "calisiyor" && <a href={CANLI_GORUNUM} target="_blank" rel="noreferrer">Canlı izle ↗</a>}
              <button type="button" className="tehlike" onClick={() => islem(i.id, "iptal")} disabled={i.iptal_istendi}>
                {i.iptal_istendi ? "İptal ediliyor…" : "İptal"}
              </button>
            </div>
          </div>
        ))}
      </div>

      <h2>Geçmiş</h2>
      {gecmis.length === 0 ? <div className="kart soluk">Henüz biten tarama yok.</div> : (
        <table>
          <thead>
            <tr>
              <th>Zaman</th><th>Arama</th><th>Site</th><th>Mod</th><th className="gizle-mobil">Tetikleyen</th>
              <th>Sonuç</th><th>Durum</th>
            </tr>
          </thead>
          <tbody>
            {gecmis.map((i) => (
              <tr key={i.id}>
                <td>{tarihSaat(i.baslangic ?? i.planlanan)}</td>
                <td>{i.arama_adi ?? "—"}</td>
                <td>{SITE_ADLARI[i.site]}</td>
                <td>{MOD_ADLARI[i.mod]}</td>
                <td className="gizle-mobil">{TETIK_ADLARI[i.tetikleyen]}</td>
                <td><Sayilar i={i} /></td>
                <td className={i.durum === "bitti" ? "tamam" : i.durum === "hata" ? "hata" : "soluk"}>
                  {DURUM_ADLARI[i.durum]}{i.sebep && <>: {i.sebep}</>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
