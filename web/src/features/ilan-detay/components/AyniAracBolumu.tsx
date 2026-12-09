"use client";

import Link from "next/link";
import { km, tarihSaat, tl } from "@/shared/lib/bicim";
import { Bolum, Button, HataKutusu, Plaka } from "@/shared/ui";
import { useAyniArac } from "../hooks";
import type { AracIlani, IlanDetay } from "../types";

function Satir({ a, eylem }: { a: AracIlani; eylem: React.ReactNode }) {
  return (
    <li className="flex flex-col gap-2 border-b border-cizgi py-3 last:border-0 sm:flex-row sm:items-center">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <Plaka kaynak={a.kaynak} />
          <Link href={`/ilanlar/${a.id}`} className="font-semibold hover:underline">{tl(a.son_fiyat)}</Link>
          <span className="text-sm text-soluk">{[a.km != null ? km(a.km) : null, a.renk, a.il].filter(Boolean).join(" · ")}</span>
        </div>
        <p className="mt-0.5 text-xs text-soluk">
          {tarihSaat(a.ilk_gorulme)} – {tarihSaat(a.son_gorulme)} ·{" "}
          <a href={a.url} target="_blank" rel="noreferrer" className="text-plaka hover:underline">sitede aç</a>
        </p>
      </div>
      {eylem}
    </li>
  );
}

/** Aynı aracın diğer ilanları (ayırma) ve olası eşleşmeler (birleştirme). */
export function AyniAracBolumu({ ilan }: { ilan: IlanDetay }) {
  const islem = useAyniArac(ilan.id);
  if (!ilan.ayni_arac.length && !ilan.olasi_ayni.length) return null;
  return (
    <Bolum baslik="Aynı araç">
      {ilan.ayni_arac.length > 0 && (
        <>
          <h3 className="font-semibold">Bu aracın diğer ilanları</h3>
          <ul>
            {ilan.ayni_arac.map((a) => (
              <Satir key={a.id} a={a} eylem={
                <Button varyant="ikincil" disabled={islem.isPending}
                        onClick={() => islem.mutate({ tur: "ayir", digerId: a.id })}>Aynı araç değil</Button>} />
            ))}
          </ul>
        </>
      )}
      {ilan.olasi_ayni.length > 0 && (
        <>
          <h3 className="mt-3 font-semibold">Aynı araç olabilir</h3>
          <p className="text-sm text-soluk">Yıl ve km yakın, diğer özellikler çelişmiyor. Fotoğraflara bakıp aynıysa birleştirin.</p>
          <ul>
            {ilan.olasi_ayni.map((a) => (
              <Satir key={a.id} a={a} eylem={
                <Button varyant="ikincil" disabled={islem.isPending}
                        onClick={() => islem.mutate({ tur: "birlestir", digerId: a.id })}>Aynı araç, birleştir</Button>} />
            ))}
          </ul>
        </>
      )}
      {islem.isError && <HataKutusu hata={islem.error} className="mt-3" />}
    </Bolum>
  );
}
