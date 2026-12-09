"use client";

import { Fragment, useEffect, useState } from "react";
import { api, sayi, type Tercihler } from "@/legacy/lib/api";

const SATICI: Record<string, string> = { sahibinden: "Sahibinden", galeri: "Galeri", yetkili_bayi: "Yetkili bayi" };

export default function TercihlerSayfasi() {
  const [t, setT] = useState<Tercihler | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  useEffect(() => {
    api<Tercihler>("/api/tercihler").then(setT).catch((e) => setHata(e.message));
  }, []);

  async function sifirla() {
    if (!window.confirm("Öğrenilen kurallar sıfırlansın mı? (İlgilenmiyorum işaretleri kalır.)")) return;
    await api("/api/tercihler", { method: "DELETE" });
    setT(await api<Tercihler>("/api/tercihler"));
  }

  if (!t) return <p className={hata ? "hata" : "soluk"}>{hata ?? "Yükleniyor…"}</p>;
  const k = t.kurallar;
  const satirlar: [string, string][] = [];
  if (k.renkler.length) satirlar.push(["Renk", `${k.renkler.join(", ")} istemiyorsunuz`]);
  if (k.iller.length) satirlar.push(["Konum", `${k.iller.join(", ")} istemiyorsunuz`]);
  if (k.satici_tipleri.length) satirlar.push(["Satıcı", `${k.satici_tipleri.map((s) => SATICI[s] ?? s).join(", ")} istemiyorsunuz`]);
  if (k.km_ust != null) satirlar.push(["Km", `${sayi(k.km_ust)} km ve üstü fazla`]);
  if (k.sapma_ust != null) satirlar.push(["Fiyat", `piyasanın %${k.sapma_ust.toLocaleString("tr-TR")} ve daha üstü pahalı`]);
  if (k.hasarli) satirlar.push(["Hasar", "hasar/tramer kaydı olanları istemiyorsunuz"]);

  return (
    <>
      <h1>Tercihler</h1>
      <p className="soluk">
        Bir ilana &quot;İlgilenmiyorum&quot; derken neden seçerseniz sistem bundan kural çıkarır (aynı nedenle en az 2 kez).
        Kurala uymayan yeni ilanlar bildirimde tek tek yazılmaz, listede &quot;tercihinize uymuyor&quot; diye işaretlenir.
      </p>
      <div className="kart" style={{ marginBottom: 16 }}>
        <h2 style={{ marginTop: 0 }}>Öğrenilen kurallar</h2>
        {satirlar.length ? (
          <dl className="ozellikler">
            {satirlar.map(([a, b]) => <Fragment key={a}><dt>{a}</dt><dd>{b}</dd></Fragment>)}
          </dl>
        ) : <p className="soluk">Henüz kural yok.</p>}
        {Object.keys(t.nedenler).length > 0 && (
          <p className="soluk">Verdiğiniz nedenler: {Object.entries(t.nedenler).map(([a, n]) => `${a} (${n})`).join(", ")}</p>
        )}
        <button onClick={sifirla}>Kuralları sıfırla</button>
      </div>
      <div className="kart">
        <h2 style={{ marginTop: 0 }}>Kişisel uygunluk puanı</h2>
        <p>
          {t.takip_sayisi} takip edilen, {t.red_sayisi} reddedilen ilan.{" "}
          {t.puan_hazir
            ? "İlan listesinde “Bana uygun” sıralaması ve uygunluk puanı açık."
            : `Puan için en az ${t.gereken} takip edilen ve ${t.gereken} reddedilen ilan gerekiyor.`}
        </p>
      </div>
    </>
  );
}
