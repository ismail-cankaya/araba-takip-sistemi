"use client";

import { LayoutGrid, Search, SlidersHorizontal, Table2, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Button, Checkbox, Chip, ChipGrubu, Field, IconButton, Input, Select, Sheet } from "@/shared/ui";
import type { IlanFiltresi } from "../filtre";
import { useAramaAdlari } from "../hooks";
import { KAYNAKLAR, SIRALAMALAR, type IlanDurumu, type Siralama } from "../types";

type Props = {
  filtre: IlanFiltresi;
  degistir: (d: Partial<IlanFiltresi>) => void;
  kisiselVar: boolean;
  gorunum: "kart" | "tablo";
  setGorunum: (g: "kart" | "tablo") => void;
};

const CIPLER: { ad: string; durum: IlanDurumu | null; takip: boolean }[] = [
  { ad: "Tümü", durum: null, takip: false },
  { ad: "Yeni", durum: "yeni", takip: false },
  { ad: "Fiyatı düşen", durum: "dusen", takip: false },
  { ad: "Fırsat", durum: "firsat", takip: false },
  { ad: "Takipte", durum: null, takip: true },
];

function AramaKutusu({ q, degistir }: { q: string; degistir: Props["degistir"] }) {
  const [metin, setMetin] = useState(q);
  const [onceki, setOnceki] = useState(q);
  if (q !== onceki) { setOnceki(q); setMetin(q); } // geri tuşu / dış değişiklik
  useEffect(() => {
    if (metin === q) return;
    const t = setTimeout(() => degistir({ q: metin }), 300);
    return () => clearTimeout(t);
  }, [metin, q, degistir]);
  return (
    <div className="relative min-w-0 flex-1">
      <Search className="pointer-events-none absolute top-1/2 left-3 size-[18px] -translate-y-1/2 text-soluk" aria-hidden />
      <Input type="search" value={metin} onChange={(e) => setMetin(e.target.value)} aria-label="İlanlarda ara"
             placeholder="Model, il ya da ilan no" className="pl-10" enterKeyHint="search" />
      {metin && (
        <button type="button" aria-label="Aramayı temizle" onClick={() => { setMetin(""); degistir({ q: "" }); }}
                className="absolute top-0 right-0 grid size-11 place-items-center text-soluk hover:text-yazi">
          <X className="size-4" aria-hidden />
        </button>
      )}
    </div>
  );
}

function EkFiltreler({ filtre, degistir }: Pick<Props, "filtre" | "degistir">) {
  const aramalar = useAramaAdlari();
  return (
    <>
      <Field etiket="Arama">
        {(id) => (
          <Select id={id} value={filtre.arama_id ?? ""}
                  onChange={(e) => degistir({ arama_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">Tüm aramalar</option>
            {(aramalar.data ?? []).map((a) => <option key={a.id} value={a.id}>{a.ad}</option>)}
          </Select>
        )}
      </Field>
      <Field etiket="Site">
        {(id) => (
          <Select id={id} value={filtre.kaynak ?? ""} onChange={(e) => degistir({ kaynak: e.target.value || null })}>
            <option value="">İki site</option>
            {KAYNAKLAR.map(([k, ad]) => <option key={k} value={k}>{ad}</option>)}
          </Select>
        )}
      </Field>
      <Checkbox etiket="İlgilenmediklerimi gizle" checked={filtre.ilgilenmiyorum_gizle}
                onChange={(e) => degistir({ ilgilenmiyorum_gizle: e.target.checked })} />
    </>
  );
}

export function IlanFiltreleri({ filtre, degistir, kisiselVar, gorunum, setGorunum }: Props) {
  const [sheet, setSheet] = useState(false);
  const ekSayisi = (filtre.arama_id != null ? 1 : 0) + (filtre.kaynak ? 1 : 0) + (filtre.ilgilenmiyorum_gizle ? 0 : 1);
  const siralamalar = SIRALAMALAR.filter(([k]) => k !== "kisisel" || kisiselVar || filtre.siralama === "kisisel");
  return (
    <div className="flex flex-col gap-3">
      <div className="flex gap-2">
        <AramaKutusu q={filtre.q} degistir={degistir} />
        <Button className="lg:hidden" onClick={() => setSheet(true)} aria-label="Filtreler">
          <SlidersHorizontal className="size-4" aria-hidden />
          {ekSayisi > 0 && <span className="rakam">{ekSayisi}</span>}
        </Button>
      </div>
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
        <ChipGrubu etiket="Durum" className="lg:flex-1">
          {CIPLER.map((c) => (
            <Chip key={c.ad} aktif={filtre.durum === c.durum && filtre.sadece_takip === c.takip}
                  onClick={() => degistir({ durum: c.durum, sadece_takip: c.takip })}>{c.ad}</Chip>
          ))}
        </ChipGrubu>
        <div className="flex items-center gap-2">
          <Select aria-label="Sıralama" value={filtre.siralama} className="lg:w-60"
                  onChange={(e) => degistir({ siralama: e.target.value as Siralama })}>
            {siralamalar.map(([k, ad]) => <option key={k} value={k}>{ad}</option>)}
          </Select>
          <div className="hidden lg:flex" role="group" aria-label="Görünüm">
            <IconButton etiket="Kart görünümü" aktif={gorunum === "kart"} onClick={() => setGorunum("kart")}
                        className="aria-pressed:bg-kart aria-pressed:text-yazi"><LayoutGrid /></IconButton>
            <IconButton etiket="Tablo görünümü" aktif={gorunum === "tablo"} onClick={() => setGorunum("tablo")}
                        className="aria-pressed:bg-kart aria-pressed:text-yazi"><Table2 /></IconButton>
          </div>
        </div>
      </div>
      <div className="hidden gap-4 lg:grid lg:grid-cols-[1fr_1fr_auto] lg:items-end">
        <EkFiltreler filtre={filtre} degistir={degistir} />
      </div>
      <Sheet acik={sheet} onKapat={() => setSheet(false)} baslik="Filtreler">
        <div className="flex flex-col gap-4">
          <EkFiltreler filtre={filtre} degistir={degistir} />
          <Button varyant="birincil" onClick={() => setSheet(false)}>Sonuçları göster</Button>
        </div>
      </Sheet>
    </div>
  );
}
