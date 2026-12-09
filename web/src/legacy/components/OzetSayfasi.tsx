"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import PiyasaRozeti from "@/legacy/components/PiyasaRozeti";
import { api, type GunlukOzet, type OzetIlani, sayi, tarihSaat, tl } from "@/legacy/lib/api";

const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];

function gunAdi(iso: string) {
  const [y, a, g] = iso.split("-").map(Number);
  return `${g} ${AYLAR[a - 1]} ${y}`;
}

function IlanSatiri({ i, dusus }: { i: OzetIlani; dusus?: boolean }) {
  return (
    <li style={{ marginBottom: 6 }}>
      <Link href={`/ilanlar/${i.id}`}>{i.ad}{i.yil ? ` ${i.yil}` : ""}</Link>
      {i.km != null && <> · {sayi(i.km)} km</>}
      {" · "}
      {dusus && i.eski != null
        ? <>{tl(i.eski)} → <b>{tl(i.fiyat)}</b> (%{String(i.dusus_yuzde).replace(".", ",")})</>
        : <b>{tl(i.fiyat)}</b>}
      {" "}<PiyasaRozeti sapma={i.sapma} />
      {i.yeni && <span className="rozet yeni">yeni</span>}
      {i.uyarilar.length > 0 && <div className="soluk" style={{ fontSize: 13 }}>{i.uyarilar.join(" · ")}</div>}
    </li>
  );
}

function OzetKarti({ o }: { o: GunlukOzet }) {
  const v = o.veri;
  return (
    <div className="kart" style={{ marginBottom: 16 }}>
      <h2 style={{ marginTop: 0 }}>
        {gunAdi(o.tarih)}{" "}
        <span className="soluk" style={{ fontSize: 13, fontWeight: "normal" }}>
          {o.gonderildi ? "bildirim gönderildi" : "bildirim gönderilmedi"} · {tarihSaat(o.zaman)}
        </span>
      </h2>
      {!v.kayit.adet ? <p className="soluk">Bu gün kayıt yapılmadı.</p> : (
        <>
          <p>{v.kayit.adet} kayıt ({v.kayit.aramalar.join(", ")}) · {v.yeni} yeni ilan · {v.dusen_sayisi} fiyat düşüşü</p>
          {v.firsatlar.length > 0 && (
            <>
              <h3>Piyasanın altında ({v.firsat_sayisi})</h3>
              <ul>{v.firsatlar.map((i) => <IlanSatiri key={i.id} i={i} />)}</ul>
            </>
          )}
          {v.dusenler.length > 0 && (
            <>
              <h3>Fiyatı düşenler ({v.dusen_sayisi})</h3>
              <ul>{v.dusenler.map((i) => <IlanSatiri key={i.id} i={i} dusus />)}</ul>
            </>
          )}
          {o.yorum && <p><b>Yorum:</b> {o.yorum}</p>}
          {o.yorum_kaynagi && <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>Yorum: {o.yorum_kaynagi}</p>}
        </>
      )}
    </div>
  );
}

export default function OzetSayfasi() {
  const [ozetler, setOzetler] = useState<GunlukOzet[] | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);

  useEffect(() => {
    api<GunlukOzet[]>("/api/ozetler").then(setOzetler).catch((e) => setHata(e.message));
  }, []);

  async function olustur(gonder: boolean) {
    setCalisiyor(true);
    try {
      const yeni = await api<GunlukOzet>("/api/ozetler", { method: "POST", body: JSON.stringify({ gonder }) });
      setOzetler((eski) => [yeni, ...(eski ?? []).filter((o) => o.tarih !== yeni.tarih)]);
      setHata(null);
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setCalisiyor(false);
    }
  }

  return (
    <>
      <h1>Günlük özet</h1>
      <p className="soluk">
        Her akşam günün kayıtlarından bir özet hazırlanır ve Telegram/telefon bildirimi olarak gönderilir.
        Sayılar ilanlardan hesaplanır; yorum, yapay zekânın kısa önerisidir ve içinde ilanlarda olmayan bir sayı geçerse gösterilmez.
      </p>
      <p style={{ display: "flex", gap: 8 }}>
        <button onClick={() => olustur(false)} disabled={calisiyor}>{calisiyor ? "Hazırlanıyor…" : "Bugünün özetini oluştur"}</button>
        <button onClick={() => olustur(true)} disabled={calisiyor}>Oluştur ve gönder</button>
      </p>
      {hata && <p className="hata">{hata}</p>}
      {ozetler && !ozetler.length && <p className="soluk">Henüz özet yok.</p>}
      {ozetler?.map((o) => <OzetKarti key={o.tarih} o={o} />)}
    </>
  );
}
