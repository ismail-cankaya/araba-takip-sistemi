"use client";

import { useState } from "react";
import { PARCALAR, type HasarTercihi, type ParcaKurali } from "@/shared/lib/hasar";
import { Bolum, Button, Checkbox, Field, HataKutusu, Input, Select, Skeleton } from "@/shared/ui";
import { useHasarTercihi, useHasarTercihiKaydet } from "../hooks";

const KURALLAR: [ParcaKurali, string][] = [["farketmez", "Fark etmez"], ["degisen", "Değişen olmasın"], ["boya", "Boya da olmasın"]];
const EYLEMLER: [HasarTercihi["eylem"], string, string][] = [
  ["isaretle", "Kırmızı işaretle", "İlanlar listede kalır, uymayan kısım kırmızı görünür."],
  ["gizle", "Listeden gizle", "Uymayan ilanlar listede ve ana sayfada görünmez (takip ettikleriniz hariç)."],
];

const sayiYaz = (v: string) => (v.trim() === "" ? null : Math.max(0, Math.floor(Number(v))));

function Sayi({ etiket, deger, degisti, ipucu }: { etiket: string; deger: number | null; degisti: (v: number | null) => void; ipucu: string }) {
  return (
    <Field etiket={etiket} ipucu={ipucu}>
      {(id) => <Input id={id} type="number" min={0} inputMode="numeric" placeholder="Sınır yok"
                      value={deger ?? ""} onChange={(e) => degisti(sayiYaz(e.target.value))} />}
    </Field>
  );
}

function Form({ ilk }: { ilk: HasarTercihi }) {
  const [t, setT] = useState(ilk);
  const kaydet = useHasarTercihiKaydet();
  const g = (d: Partial<HasarTercihi>) => {
    setT((s) => ({ ...s, ...d }));
    if (kaydet.isSuccess) kaydet.reset();
  };
  const parcaDegistir = (k: string, v: ParcaKurali) => {
    const parcalar = { ...t.parcalar };
    if (v === "farketmez") delete parcalar[k];
    else parcalar[k] = v;
    g({ parcalar });
  };
  return (
    <form id="hasar-tercihleri" onSubmit={(e) => { e.preventDefault(); kaydet.mutate(t); }}>
      <Bolum baslik="Hasar tercihleri"
             aciklama="İstemediğiniz boya / değişen durumlarını seçin. Hasar bilgisi olmayan ilanlar gizlenmez; açıklama ile site farklıysa açıklama esas alınır.">
        <fieldset>
          <legend className="mb-2 text-sm font-medium">Parçalar</legend>
          <ul className="grid gap-x-5 gap-y-2 sm:grid-cols-2 xl:grid-cols-3">
            {PARCALAR.map(([k, ad]) => (
              <li key={k} className="flex items-center justify-between gap-3">
                <label htmlFor={`parca-${k}`} className="text-[15px]">{ad}</label>
                <div className="w-44 shrink-0">
                  <Select id={`parca-${k}`} data-parca={k} value={t.parcalar[k] ?? "farketmez"}
                          onChange={(e) => parcaDegistir(k, e.target.value as ParcaKurali)}>
                    {KURALLAR.map(([v, e]) => <option key={v} value={v}>{e}</option>)}
                  </Select>
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-sm text-soluk">&quot;Boya da olmasın&quot; değişen ve boyalıyı kapsar; lokal boya serbesttir.</p>
        </fieldset>
        <div className="mt-5 grid gap-5 sm:grid-cols-3">
          <Sayi etiket="En çok değişen parça" deger={t.en_cok_degisen} degisti={(v) => g({ en_cok_degisen: v })}
                ipucu="Boş bırakılırsa sınır yok." />
          <Sayi etiket="En çok boyalı parça" deger={t.en_cok_boyali} degisti={(v) => g({ en_cok_boyali: v })}
                ipucu="Lokal boyalı sayılmaz." />
          <Sayi etiket="Tramer üst sınırı (TL)" deger={t.tramer_ust} degisti={(v) => g({ tramer_ust: v })}
                ipucu="Bu tutarın üstü uymaz." />
        </div>
        <Checkbox className="mt-3" etiket="Ağır hasar kayıtlı olmasın" checked={t.agir_hasar}
                  onChange={(e) => g({ agir_hasar: e.target.checked })} />
        <fieldset className="mt-4">
          <legend className="mb-2 text-sm font-medium">Uymayan ilanlar</legend>
          <div className="flex flex-col gap-2">
            {EYLEMLER.map(([v, ad, ipucu]) => (
              <div key={v} className="flex items-start gap-2.5">
                <input type="radio" id={`hasar-eylem-${v}`} name="hasar-eylem" value={v} checked={t.eylem === v}
                       aria-describedby={`hasar-eylem-${v}-ipucu`} onChange={() => g({ eylem: v })}
                       className="mt-1 size-5 shrink-0 cursor-pointer accent-[var(--plaka)]" />
                <div>
                  <label htmlFor={`hasar-eylem-${v}`} className="cursor-pointer text-[15px]">{ad}</label>
                  <p id={`hasar-eylem-${v}-ipucu`} className="text-sm text-soluk">{ipucu}</p>
                </div>
              </div>
            ))}
          </div>
        </fieldset>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <Button type="submit" varyant="birincil" yukleniyor={kaydet.isPending}>Kaydet</Button>
          {kaydet.isSuccess && <span role="status" className="text-sm text-dusus">Kaydedildi.</span>}
        </div>
        {kaydet.isError && <HataKutusu hata={kaydet.error} className="mt-3" />}
      </Bolum>
    </form>
  );
}

export function HasarTercihleri() {
  const s = useHasarTercihi();
  if (s.isPending) return <Skeleton className="h-96 rounded-kart" />;
  if (s.isError) return <HataKutusu hata={s.error} />;
  return <Form ilk={s.data} />;
}
