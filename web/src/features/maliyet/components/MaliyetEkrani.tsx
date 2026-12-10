"use client";

import { useState } from "react";
import { Bolum, Button, Field, HataKutusu, Input, Skeleton } from "@/shared/ui";
import { useMaliyetAyarlari, useMaliyetAyarlariKaydet } from "../hooks";
import { alanDegeri, degisiklikGovdesi, MALIYET_ALANLARI, type MaliyetAyarlari } from "../types";

function Form({ a }: { a: MaliyetAyarlari }) {
  const [taslak, setTaslak] = useState<Record<string, string>>({});
  const kaydet = useMaliyetAyarlariKaydet();
  return (
    <form className="flex flex-col gap-4 pb-24 lg:pb-0"
          onSubmit={(e) => { e.preventDefault(); kaydet.mutate(degisiklikGovdesi(taslak), { onSuccess: () => setTaslak({}) }); }}>
      {MALIYET_ALANLARI.map((g) => (
        <Bolum key={g.baslik} baslik={g.baslik}>
          <div className="grid gap-4 sm:grid-cols-2">
            {g.alanlar.map((f) => (
              <Field key={f.yol} etiket={f.ad} ipucu={f.birim}>
                {(id) => <Input id={id} type="number" step={f.adim} inputMode="decimal" value={taslak[f.yol] ?? String(alanDegeri(a, f))}
                                onChange={(e) => setTaslak({ ...taslak, [f.yol]: e.target.value })} />}
              </Field>
            ))}
          </div>
        </Bolum>
      ))}
      <p className="text-sm text-soluk">
        Varsayılan yakıt fiyatları İstanbul, 6 Aralık 2026. MTV 2026 tarifesinden (Seri No: 58 MTV Genel Tebliği) otomatik hesaplanır.
      </p>
      {kaydet.isError && <HataKutusu hata={kaydet.error} />}
      <div className="fixed inset-x-0 bottom-[calc(57px+env(safe-area-inset-bottom))] z-30 border-t border-cizgi bg-kart/95 px-4 py-2
                      backdrop-blur lg:static lg:border-0 lg:bg-transparent lg:p-0 lg:backdrop-blur-none">
        <div className="mx-auto flex max-w-xl items-center gap-3 lg:mx-0">
          <Button type="submit" varyant="birincil" className="flex-1 lg:flex-none" yukleniyor={kaydet.isPending}>Kaydet</Button>
          {kaydet.isSuccess && Object.keys(taslak).length === 0 && <span role="status" className="text-sm text-dusus">Kaydedildi.</span>}
        </div>
      </div>
    </form>
  );
}

export function MaliyetEkrani() {
  const s = useMaliyetAyarlari();
  return (
    <div className="flex flex-col gap-4">
      <div>
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Maliyet ayarları</h1>
        <p className="mt-1 text-soluk">İlan sayfalarındaki yıllık sahip olma maliyeti bu varsayımlarla hesaplanır.</p>
      </div>
      {s.isPending ? <Skeleton className="h-96 rounded-kart" /> : s.isError ? <HataKutusu hata={s.error} /> : <Form a={s.data} />}
    </div>
  );
}
