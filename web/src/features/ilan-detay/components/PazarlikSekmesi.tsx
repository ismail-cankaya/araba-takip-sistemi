"use client";

import { tl } from "@/shared/lib/bicim";
import { Bolum, HataKutusu, Skeleton } from "@/shared/ui";
import { usePazarlik } from "../hooks";

function Kutu({ etiket, deger, vurgu }: { etiket: string; deger: number; vurgu?: boolean }) {
  return (
    <div className={vurgu ? "rounded-dugme bg-sinyal p-3 text-sinyal-yazi" : "rounded-dugme bg-zemin p-3"}>
      <p className="text-sm">{etiket}</p>
      <p className="rakam font-baslik text-2xl font-bold">{tl(deger)}</p>
    </div>
  );
}

export function PazarlikSekmesi({ id }: { id: number }) {
  const o = usePazarlik(id);
  return (
    <Bolum baslik="Pazarlık">
      {o.isPending ? <Skeleton className="h-32" /> : o.isError ? <HataKutusu hata={o.error} /> : (
        <>
          <div className="grid gap-2 sm:grid-cols-3">
            <Kutu etiket="Açılış teklifi" deger={o.data.acilis} />
            <Kutu etiket={`Hedef (−%${o.data.indirim_yuzde.toLocaleString("tr-TR")})`} deger={o.data.hedef} vurgu />
            <Kutu etiket="Vazgeçme sınırı" deger={o.data.vazgecme} />
          </div>
          {o.data.gerekceler.length > 0 && (
            <ul className="mt-4 list-disc pl-5">{o.data.gerekceler.map((g) => <li key={g}>{g}</li>)}</ul>
          )}
          <p className="mt-3 text-xs text-soluk">
            Kural tabanlı bir öneridir. Ekspertiz sonucu ve aracın durumu teklifi her şeyden çok etkiler.
          </p>
        </>
      )}
    </Bolum>
  );
}
