"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { sayi } from "@/shared/lib/bicim";
import { Button } from "@/shared/ui";
import { analizKuyruguCalistir } from "../api";
import { useAnalizKuyrugu } from "../hooks";

const saat = (iso: string) => new Date(iso).toLocaleString("tr-TR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

/** Fotoğraf ve açıklama analizlerinin kuyruğu: taramadan bağımsız, tarama yokken 15 dakikada bir çalışır. */
export function AnalizKuyrugu() {
  const qc = useQueryClient();
  const sorgu = useAnalizKuyrugu();
  const [durum, setDurum] = useState<{ bekliyor?: boolean; mesaj?: string }>({});
  const k = sorgu.data;
  if (!k) return null;
  const bekleyen = k.fotograf + k.aciklama + k.risk;
  const calistir = async () => {
    setDurum({ bekliyor: true });
    try {
      await analizKuyruguCalistir();
      setDurum({});
      qc.invalidateQueries({ queryKey: ["analiz-kuyrugu"] });
    } catch (e) {
      setDurum({ mesaj: e instanceof Error ? e.message : String(e) });
    }
  };
  const son = k.son_calisma;
  return (
    <section aria-labelledby="analiz-baslik" className="flex flex-col gap-3">
      <div>
        <h2 id="analiz-baslik" className="font-baslik text-xl font-bold">Analiz kuyruğu</h2>
        <p className="text-sm text-soluk">
          Fotoğraflar (ekspertiz ve tramer görselleri) ile açıklamalar yerel modelle analiz edilir. Tarama sürerken
          beklenir; önce yayındaki ilanlar, sonra kalkmış ve eski ilanlar ele alınır.
          {!k.otomatik && " Otomatik çalışma kapalı (OTOMATIK_ANALIZ)."}
        </p>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-kart border border-cizgi bg-kart p-4">
        <div className="min-w-0">
          {bekleyen === 0 ? <p className="font-semibold">Bekleyen analiz yok</p> : (
            <p className="rakam font-semibold">
              {[k.fotograf > 0 && `${sayi(k.fotograf_ilan)} ilanda ${sayi(k.fotograf)} fotoğraf`,
                k.aciklama > 0 && `${sayi(k.aciklama)} açıklama`, k.risk > 0 && `${sayi(k.risk)} risk profili`]
                .filter(Boolean).join(" · ")} bekliyor
            </p>
          )}
          {k.calisiyor && <p className="text-sm text-dusus" role="status">Analiz sürüyor…</p>}
          {son && !k.calisiyor && (
            <p className="rakam text-sm text-soluk">
              Son çalışma {saat(son.baslangic)}: {sayi(son.fotograf)} fotoğraf, {sayi(son.aciklama)} açıklama
              {son.durdu && <span className={son.durdu === "süre doldu" ? undefined : "text-turuncu"}> · durdu: {son.durdu}</span>}
            </p>
          )}
          {durum.mesaj && <p className="text-sm text-kirmizi">{durum.mesaj}</p>}
        </div>
        {bekleyen > 0 && (
          <Button varyant="ikincil" yukleniyor={durum.bekliyor} disabled={k.calisiyor} onClick={calistir}>Şimdi çalıştır</Button>
        )}
      </div>
    </section>
  );
}
