"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { tl } from "@/shared/lib/bicim";
import { Bolum, Field, HataKutusu, Input, Skeleton } from "@/shared/ui";
import { useMaliyet } from "../hooks";

export function MaliyetSekmesi({ id }: { id: number }) {
  const [metin, setMetin] = useState("");
  const [yillikKm, setYillikKm] = useState<number | null>(null);
  useEffect(() => {
    const t = setTimeout(() => {
      const n = Number(metin);
      setYillikKm(metin && n >= 1000 ? n : null);
    }, 300);
    return () => clearTimeout(t);
  }, [metin]);
  const m = useMaliyet(id, yillikKm);

  return (
    <Bolum baslik="Yıllık sahip olma maliyeti">
      {m.isPending ? <Skeleton className="h-48" /> : m.isError ? <HataKutusu hata={m.error} /> : (
        <>
          <Field etiket="Yılda kaç km yaparsınız?" className="mb-4 max-w-56">
            {(fid) => (
              <Input id={fid} type="number" inputMode="numeric" min={1000} step={1000} value={metin}
                     placeholder={String(m.data.yillik_km)} onChange={(e) => setMetin(e.target.value)} />
            )}
          </Field>
          <ul className="flex flex-col">
            {m.data.kalemler.map((k) => (
              <li key={k.anahtar} className="flex items-start justify-between gap-4 border-b border-cizgi py-2.5">
                <div className="min-w-0">
                  <p>{k.ad}</p>
                  {k.aciklama && <p className="text-xs text-soluk">{k.aciklama}</p>}
                </div>
                <span className="rakam whitespace-nowrap">{k.tutar == null ? "bilinmiyor" : tl(k.tutar)}</span>
              </li>
            ))}
            <li className="flex justify-between gap-4 pt-3 font-semibold">
              <span>Yıllık toplam</span><span className="rakam font-baslik text-xl">{tl(m.data.yillik_toplam)}</span>
            </li>
          </ul>
          <p className="mt-2 text-soluk">
            Ayda <b className="text-yazi">{tl(m.data.aylik)}</b> · km başı{" "}
            <b className="text-yazi">{m.data.km_basi.toLocaleString("tr-TR")} ₺</b>
            {m.data.eksik.length > 0 && <> (hesaba katılmayan: {m.data.eksik.join(", ")})</>}
          </p>
          <p className="mt-3 text-xs text-soluk">
            Sigorta, kasko ve bakım tahminidir; kendi teklifinizle{" "}
            <Link href="/maliyet" className="text-plaka hover:underline">maliyet ayarlarından</Link> güncelleyin. 2018 ve
            sonrası araçlarda MTV en düşük değer dilimiyle hesaplanır, gerçek tutar daha yüksek olabilir.
          </p>
        </>
      )}
    </Bolum>
  );
}
