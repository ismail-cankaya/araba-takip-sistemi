"use client";

import { useEffect, useState } from "react";
import { api, type RaporSonucu, tarihSaat } from "@/legacy/lib/api";

const TUR_ADI = { tramer: "Tramer sorgusu", ekspertiz: "Ekspertiz raporu" };

export default function RaporKarti({ id }: { id: number }) {
  const [liste, setListe] = useState<RaporSonucu[]>([]);
  const [tur, setTur] = useState<"tramer" | "ekspertiz">("tramer");
  const [metin, setMetin] = useState("");
  const [durum, setDurum] = useState<string | null>(null);

  useEffect(() => {
    api<RaporSonucu[]>(`/api/ilanlar/${id}/raporlar`).then(setListe).catch((e) => setDurum(e.message));
  }, [id]);

  async function gonder() {
    setDurum("Yerel modelle okunuyor… (ilk seferde 1 dakikayı bulabilir)");
    try {
      const r = await api<RaporSonucu>(`/api/ilanlar/${id}/raporlar`, {
        method: "POST", body: JSON.stringify({ tur, metin }),
      });
      setListe([r, ...liste.filter((x) => x.id !== r.id)]);
      setMetin("");
      setDurum(r.durum === "tamam" ? null : "Yerel model çalışmadı; yalnızca basit kurallarla okundu.");
    } catch (e) {
      setDurum((e as Error).message);
    }
  }

  return (
    <div className="kart" style={{ marginTop: 16 }}>
      <h2 style={{ marginTop: 0 }}>Tramer ve ekspertiz</h2>
      {liste.map((r) => (
        <div key={r.id} style={{ marginBottom: 12 }}>
          <b>{TUR_ADI[r.tur]}</b> <span className="soluk" style={{ fontSize: 12 }}>{tarihSaat(r.zaman)} · {r.kaynak}</span>
          <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>{r.yorumlar.map((y) => <li key={y}>{y}</li>)}</ul>
        </div>
      ))}
      <div style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6 }}>
        <select value={tur} onChange={(e) => setTur(e.target.value as "tramer" | "ekspertiz")}>
          <option value="tramer">Tramer sorgusu</option>
          <option value="ekspertiz">Ekspertiz raporu</option>
        </select>
        <span className="soluk" style={{ fontSize: 12 }}>metnini aşağıya yapıştırın</span>
      </div>
      <textarea rows={5} style={{ width: "100%" }} value={metin} onChange={(e) => setMetin(e.target.value)}
        placeholder="ör. 12.03.2021 Hasar tutarı: 8.500 TL … / Kaput: Boyalı, Tavan: Orijinal …" />
      <button onClick={gonder} disabled={metin.trim().length < 20} style={{ marginTop: 8 }}>Yorumla</button>
      {durum && <span className="soluk" style={{ marginLeft: 8 }}>{durum}</span>}
      <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>
        Plaka, şasi no ve telefon silinir; metnin kendisi saklanmaz, yalnızca çıkarılan bilgiler kalır. Model yanılabilir.
      </p>
    </div>
  );
}
