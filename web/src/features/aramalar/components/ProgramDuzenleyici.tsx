"use client";

import { Plus, Trash2 } from "lucide-react";
import { GUN_ADLARI, SITE_ADLARI, type TaramaSitesi } from "@/features/taramalar";
import { cn } from "@/shared/lib/cn";
import { Button, Checkbox, IconButton, Input, Select } from "@/shared/ui";
import type { ProgramSatiri } from "../types";

const SITELER: TaramaSitesi[] = ["arabam", "sahibinden"];
export const yeniProgramSatiri = (): ProgramSatiri => ({ gunler: [0, 1, 2, 3, 4, 5, 6], saat: "09:00", mod: "hizli", siteler: ["arabam"] });

export function ProgramDuzenleyici({ satirlar, degisti }: { satirlar: ProgramSatiri[]; degisti: (s: ProgramSatiri[]) => void }) {
  const guncelle = (i: number, d: Partial<ProgramSatiri>) => degisti(satirlar.map((s, j) => (j === i ? { ...s, ...d } : s)));
  return (
    <div className="flex flex-col gap-3">
      {satirlar.length === 0 && <p className="text-sm text-soluk">Henüz program satırı yok; bir satır ekleyin.</p>}
      {satirlar.map((s, i) => (
        <div key={i} className="flex flex-col gap-3 rounded-dugme border border-cizgi bg-zemin/60 p-3">
          <div className="grid grid-cols-7 gap-1" role="group" aria-label={`Satır ${i + 1} günleri`}>
            {GUN_ADLARI.map((ad, g) => {
              const secili = s.gunler.includes(g);
              return (
                <button type="button" key={ad} aria-pressed={secili}
                        onClick={() => guncelle(i, { gunler: secili ? s.gunler.filter((x) => x !== g) : [...s.gunler, g].sort() })}
                        className={cn("h-11 rounded-[10px] border text-sm font-medium",
                                      secili ? "border-yazi bg-yazi text-kart" : "border-cizgi bg-kart text-soluk")}>
                  {ad}
                </button>
              );
            })}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Input type="time" value={s.saat} aria-label="Saat" className="w-32" onChange={(e) => guncelle(i, { saat: e.target.value })} />
            <Select value={s.mod} aria-label="Mod" className="w-auto min-w-0 flex-1"
                    onChange={(e) => guncelle(i, { mod: e.target.value as ProgramSatiri["mod"] })}>
              <option value="hizli">Hızlı (yalnız liste)</option>
              <option value="detayli">Detaylı (açıklamalar da)</option>
            </Select>
            <IconButton etiket="Satırı sil" onClick={() => degisti(satirlar.filter((_, j) => j !== i))} className="text-kirmizi">
              <Trash2 />
            </IconButton>
          </div>
          <div className="flex flex-wrap gap-x-5">
            {SITELER.map((site) => (
              <Checkbox key={site} etiket={SITE_ADLARI[site]} checked={s.siteler.includes(site)}
                        onChange={(e) => guncelle(i, { siteler: e.target.checked ? [...s.siteler, site] : s.siteler.filter((x) => x !== site) })} />
            ))}
          </div>
          {(s.gunler.length === 0 || s.siteler.length === 0) && <p className="text-sm text-kirmizi">En az bir gün ve bir site seçin.</p>}
        </div>
      ))}
      <Button className="self-start" onClick={() => degisti([...satirlar, yeniProgramSatiri()])}>
        <Plus className="size-4" aria-hidden />Program satırı ekle
      </Button>
    </div>
  );
}
