"use client";

import Link from "next/link";
import { useState } from "react";
import { taramaBaslat, type TaramaModu, type TaramaSitesi } from "@/legacy/lib/api";

export default function TaramaDugmeleri({ aramaId, siteler }: { aramaId: number; siteler: TaramaSitesi[] }) {
  const [durum, setDurum] = useState<{ mesaj: string; hata: boolean } | null>(null);
  const [zorla, setZorla] = useState<TaramaModu | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);

  async function baslat(mod: TaramaModu, zorlaIle = false) {
    setCalisiyor(true);
    const r = await taramaBaslat(aramaId, mod, siteler, zorlaIle);
    setCalisiyor(false);
    if (r.tamam) {
      setZorla(null);
      setDurum({ mesaj: "Sıraya eklendi.", hata: false });
    } else {
      setZorla(r.zorla_gerekli ? mod : null);
      setDurum({ mesaj: r.mesaj, hata: true });
    }
  }

  if (siteler.length === 0) return <small className="soluk">Taranacak site linki yok.</small>;
  return (
    <div className="tarama-dugmeleri">
      <span className="soluk">Şimdi tara:</span>
      <button type="button" disabled={calisiyor} onClick={() => baslat("hizli")}>Hızlı</button>
      <button type="button" disabled={calisiyor} onClick={() => baslat("detayli")}>Detaylı</button>
      {durum && (
        <small className={durum.hata ? "hata" : "tamam"}>
          {durum.mesaj}{" "}
          {!durum.hata && <Link href="/taramalar">Taramalar’da izle</Link>}
        </small>
      )}
      {zorla && (
        <button type="button" className="ana" disabled={calisiyor} onClick={() => baslat(zorla, true)}>Yine de tara</button>
      )}
    </div>
  );
}
