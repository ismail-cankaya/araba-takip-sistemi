"use client";

import { Plus, X } from "lucide-react";
import { useId, useMemo, useState } from "react";
import { Button, Input, Select } from "@/shared/ui";
import { anahtar, type Filtreler, type Meta } from "../types";
import { AlanHatasi } from "./AcilirBolum";
import { SecimListesi } from "./SecimListesi";

type Props = { f: Filtreler; degistir: (d: Partial<Filtreler>) => void; meta: Meta };

function Aralik({ etiket, alt, ust, adim = 1, degisti }: {
  etiket: string; alt: number | null; ust: number | null; adim?: number; degisti: (alt: number | null, ust: number | null) => void;
}) {
  const sayi = (v: string) => (v === "" ? null : Number(v));
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium">{etiket}</legend>
      <div className="flex items-center gap-2">
        <Input type="number" inputMode="numeric" step={adim} placeholder="en az" aria-label={`${etiket} en az`} value={alt ?? ""}
               onChange={(e) => degisti(sayi(e.target.value), ust)} />
        <span className="text-soluk">–</span>
        <Input type="number" inputMode="numeric" step={adim} placeholder="en çok" aria-label={`${etiket} en çok`} value={ust ?? ""}
               onChange={(e) => degisti(alt, sayi(e.target.value))} />
      </div>
    </fieldset>
  );
}

function ModelSecimi({ f, degistir, meta }: Props) {
  const [marka, setMarka] = useState("");
  const [model, setModel] = useState("");
  const listeId = useId();
  const markaAdi = useMemo(() => Object.fromEntries(meta.markalar.map((m) => [m.anahtar, m.ad])), [meta]);
  function ekle() {
    if (!marka || !model.trim()) return;
    const k = `${marka}/${anahtar(model)}`;
    if (!f.modeller.includes(k)) degistir({ modeller: [...f.modeller, k] });
    setModel("");
  }
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium">Model</legend>
      <div className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
        <Select value={marka} aria-label="Model için marka" onChange={(e) => setMarka(e.target.value)}>
          <option value="">Marka seçin</option>
          {meta.markalar.map((m) => <option key={m.anahtar} value={m.anahtar}>{m.ad}</option>)}
        </Select>
        <Input list={listeId} placeholder="model (ör. Clio)" aria-label="Model adı" value={model} onChange={(e) => setModel(e.target.value)}
               onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); ekle(); } }} />
        <datalist id={listeId}>{(meta.modeller[marka] ?? []).map((m) => <option key={m.anahtar} value={m.ad} />)}</datalist>
        <Button onClick={ekle} disabled={!marka || !model.trim()}><Plus className="size-4" aria-hidden />Ekle</Button>
      </div>
      {f.modeller.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {f.modeller.map((m) => {
            const [mk, md] = m.split("/");
            return (
              <button key={m} type="button" aria-label={`${markaAdi[mk] ?? mk} ${md} modelini kaldır`}
                      onClick={() => degistir({ modeller: f.modeller.filter((x) => x !== m) })}
                      className="inline-flex h-9 items-center gap-1 rounded-full bg-yazi pr-2 pl-3 text-sm text-kart">
                {markaAdi[mk] ?? mk} {md}<X className="size-3.5" aria-hidden />
              </button>
            );
          })}
        </div>
      )}
      <p className="mt-1.5 text-sm text-soluk">Model seçerseniz her model için ayrı arabam.com linki üretilir.</p>
    </fieldset>
  );
}

const secenek = (l: { anahtar: string; ad: string }[]) => l.map((x) => ({ deger: x.anahtar, ad: x.ad }));
const duz = (l: string[]) => l.map((x) => ({ deger: x, ad: x }));

/** Marka ve model seçimi (bölüm gövdesi). */
export function MarkaModelAlanlari({ f, degistir, meta }: Props) {
  return (
    <div className="flex flex-col gap-5">
      <div>
        <SecimListesi etiket="Marka" aranabilir secenekler={secenek(meta.markalar)} secili={f.markalar}
                      degisti={(v) => degistir({ markalar: v })} />
        <p className="mt-1.5 text-sm text-soluk">Liste, arabam.com sayfası ilk kez tarandığında dolar.</p>
      </div>
      <ModelSecimi f={f} degistir={degistir} meta={meta} />
    </div>
  );
}

/** Fiyat, yıl ve km aralıkları; hatalar alanın altında. */
export function AralikAlanlari({ f, degistir, hatalar = {} }: Omit<Props, "meta"> & { hatalar?: Record<string, string> }) {
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <div data-alan="fiyat">
        <Aralik etiket="Fiyat (₺)" adim={1000} alt={f.fiyat_min} ust={f.fiyat_max}
                degisti={(a, u) => degistir({ fiyat_min: a, fiyat_max: u })} />
        <AlanHatasi mesaj={hatalar.fiyat} />
      </div>
      <div data-alan="yil">
        <Aralik etiket="Yıl" alt={f.yil_min} ust={f.yil_max} degisti={(a, u) => degistir({ yil_min: a, yil_max: u })} />
        <AlanHatasi mesaj={hatalar.yil} />
      </div>
      <div data-alan="km">
        <Aralik etiket="Km" adim={1000} alt={f.km_min} ust={f.km_max} degisti={(a, u) => degistir({ km_min: a, km_max: u })} />
        <AlanHatasi mesaj={hatalar.km} />
      </div>
    </div>
  );
}

/** Yakıt, vites, satıcı, kasa, renk, il. */
export function OzellikAlanlari({ f, degistir, meta }: Props) {
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <SecimListesi etiket="Yakıt" secenekler={secenek(meta.yakitlar)} secili={f.yakitlar} degisti={(v) => degistir({ yakitlar: v })} />
      <SecimListesi etiket="Vites" secenekler={secenek(meta.vitesler)} secili={f.vitesler} degisti={(v) => degistir({ vitesler: v })} />
      <SecimListesi etiket="Satıcı" secenekler={secenek(meta.satici_tipleri)} secili={f.satici_tipleri}
                    degisti={(v) => degistir({ satici_tipleri: v })} />
      <SecimListesi etiket="Kasa tipi" secenekler={duz(meta.kasalar)} secili={f.kasalar} degisti={(v) => degistir({ kasalar: v })} />
      <SecimListesi etiket="Renk" aranabilir secenekler={duz(meta.renkler)} secili={f.renkler} degisti={(v) => degistir({ renkler: v })} />
      <SecimListesi etiket="İl" aranabilir secenekler={secenek(meta.iller)} secili={f.iller} degisti={(v) => degistir({ iller: v })} />
    </div>
  );
}
