"use client";

import { useState } from "react";
import { tarihSaat } from "@/shared/lib/bicim";
import { Bolum, Button, Field, HataKutusu, Select, Textarea } from "@/shared/ui";
import { useRaporGonder, useRaporlar } from "../hooks";
import type { RaporTuru } from "../types";

const TUR_ADI: Record<RaporTuru, string> = { tramer: "Tramer sorgusu", ekspertiz: "Ekspertiz raporu" };

export function RaporBolumu({ id }: { id: number }) {
  const liste = useRaporlar(id);
  const gonder = useRaporGonder(id);
  const [tur, setTur] = useState<RaporTuru>("tramer");
  const [metin, setMetin] = useState("");
  return (
    <Bolum baslik="Tramer ve ekspertiz" aciklama="Rapor metnini yapıştırın; önemli noktalar yorumlanır.">
      {(liste.data ?? []).map((r) => (
        <div key={r.id} className="mb-4 rounded-dugme bg-zemin p-3">
          <p className="font-semibold">{TUR_ADI[r.tur]} <span className="text-xs font-normal text-soluk">{tarihSaat(r.zaman)} · {r.kaynak}</span></p>
          <ul className="mt-1.5 list-disc pl-5">{r.yorumlar.map((y) => <li key={y}>{y}</li>)}</ul>
        </div>
      ))}
      <form className="flex flex-col gap-3" onSubmit={(e) => {
        e.preventDefault();
        gonder.mutate({ tur, metin }, { onSuccess: () => setMetin("") });
      }}>
        <Field etiket="Rapor türü">
          {(fid) => (
            <Select id={fid} value={tur} onChange={(e) => setTur(e.target.value as RaporTuru)}>
              <option value="tramer">Tramer sorgusu</option>
              <option value="ekspertiz">Ekspertiz raporu</option>
            </Select>
          )}
        </Field>
        <Textarea aria-label="Rapor metni" rows={5} value={metin} onChange={(e) => setMetin(e.target.value)}
                  placeholder="ör. 12.03.2021 Hasar tutarı: 8.500 TL … / Kaput: Boyalı, Tavan: Orijinal …" />
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" disabled={metin.trim().length < 20} yukleniyor={gonder.isPending}>Yorumla</Button>
          {gonder.isPending && <span className="text-sm text-soluk">Yerel modelle okunuyor, ilk seferde bir dakikayı bulabilir.</span>}
          {gonder.data && gonder.data.durum !== "tamam" && (
            <span className="text-sm text-soluk">Yerel model çalışmadı; yalnızca basit kurallarla okundu.</span>
          )}
        </div>
        {gonder.isError && <HataKutusu hata={gonder.error} />}
        <p className="text-xs text-soluk">Plaka, şasi no ve telefon silinir; metnin kendisi saklanmaz. Model yanılabilir.</p>
      </form>
    </Bolum>
  );
}
