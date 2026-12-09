"use client";

import { useEffect, useState } from "react";
import { api, type PazarlikOnerisi, tl } from "@/legacy/lib/api";

export default function PazarlikKarti({ id }: { id: number }) {
  const [o, setO] = useState<PazarlikOnerisi | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  useEffect(() => {
    api<PazarlikOnerisi>(`/api/ilanlar/${id}/pazarlik`).then(setO).catch((e) => setHata(e.message));
  }, [id]);

  return (
    <div className="kart" style={{ marginTop: 16 }}>
      <h2 style={{ marginTop: 0 }}>Pazarlık</h2>
      {hata && <p className="hata">{hata}</p>}
      {o && (
        <>
          <div className="kutucuklar" style={{ marginBottom: 12 }}>
            <div className="kart kutucuk"><div className="etiket-adi">Açılış teklifi</div><div className="deger">{tl(o.acilis)}</div></div>
            <div className="kart kutucuk"><div className="etiket-adi">Hedef (−%{o.indirim_yuzde.toLocaleString("tr-TR")})</div><div className="deger">{tl(o.hedef)}</div></div>
            <div className="kart kutucuk"><div className="etiket-adi">Vazgeçme sınırı</div><div className="deger">{tl(o.vazgecme)}</div></div>
          </div>
          <ul style={{ margin: 0, paddingLeft: 18 }}>{o.gerekceler.map((g) => <li key={g}>{g}</li>)}</ul>
          <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>
            Kural tabanlı bir öneridir. Ekspertiz sonucu ve aracın durumu teklifi her şeyden çok etkiler.
          </p>
        </>
      )}
    </div>
  );
}
