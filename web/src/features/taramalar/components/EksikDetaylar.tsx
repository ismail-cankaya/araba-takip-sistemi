"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { sayi } from "@/shared/lib/bicim";
import { Button } from "@/shared/ui";
import { taramaBaslat } from "../api";
import { TARAMA_ANAHTARI, useEksikDetaylar } from "../hooks";
import { SITE_ADLARI, type EksikDetaySatiri } from "../types";

function Satir({ s }: { s: EksikDetaySatiri }) {
  const qc = useQueryClient();
  const [durum, setDurum] = useState<{ bekliyor?: boolean; mesaj?: string; tamam?: boolean }>({});
  const ad = `${s.arama_adi} · ${SITE_ADLARI[s.site] ?? s.site}`;
  const baslat = async () => {
    setDurum({ bekliyor: true });
    try {
      const r = await taramaBaslat(s.arama_id, "eksik", [s.site]);
      setDurum(r.tamam ? { tamam: true } : { mesaj: r.mesaj });
      if (r.tamam) qc.invalidateQueries({ queryKey: TARAMA_ANAHTARI });
    } catch (e) {
      setDurum({ mesaj: e instanceof Error ? e.message : String(e) });
    }
  };
  return (
    <li aria-label={ad} className="flex flex-wrap items-center justify-between gap-3 rounded-kart border border-cizgi bg-kart p-4">
      <div className="min-w-0">
        <p className="font-semibold">{ad}</p>
        <p className="rakam text-sm text-soluk">{sayi(s.adet)} ilanın detayı eksik</p>
        {durum.tamam && <p className="text-sm text-dusus">Sıraya eklendi.</p>}
        {durum.mesaj && <p className="text-sm text-kirmizi">{durum.mesaj}</p>}
      </div>
      <Button yukleniyor={durum.bekliyor} disabled={durum.tamam} onClick={baslat}>Eksik detayları tara</Button>
    </li>
  );
}

/** Detayı taranmamış ilanlar: liste sayfası açmadan yalnız bunların detayına giren iş başlatılır. */
export function EksikDetaylar() {
  const sorgu = useEksikDetaylar();
  if (!sorgu.data?.length) return null;
  return (
    <section aria-labelledby="eksik-baslik" className="flex flex-col gap-3">
      <div>
        <h2 id="eksik-baslik" className="font-baslik text-xl font-bold">Detayı eksik ilanlar</h2>
        <p className="text-sm text-soluk">
          Bu ilanların açıklaması ve boya/değişen bilgisi alınmadı; fırsat sıralamasına girmezler. Taramada yalnız bunların
          detayına girilir, en ucuzdan başlanır. Günlük detay sınırı geçerlidir.
        </p>
      </div>
      <ul className="grid gap-3 xl:grid-cols-2">
        {sorgu.data.map((s) => <Satir key={`${s.arama_id}-${s.site}`} s={s} />)}
      </ul>
    </section>
  );
}
