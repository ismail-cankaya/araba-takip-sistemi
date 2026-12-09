"use client";

import { X } from "lucide-react";
import { useState } from "react";
import { cn } from "@/shared/lib/cn";
import { Checkbox, Chip, Input } from "@/shared/ui";
import { anahtar } from "../types";

export type SecimSecenegi = { deger: string; ad: string };
type Props = { etiket: string; secenekler: SecimSecenegi[]; secili: string[]; degisti: (v: string[]) => void; aranabilir?: boolean };

const degistir = (secili: string[], d: string) => (secili.includes(d) ? secili.filter((x) => x !== d) : [...secili, d]);

/** Çoklu seçim: az seçenekte çip, çok seçenekte aranabilir liste. */
export function SecimListesi({ etiket, secenekler, secili, degisti, aranabilir }: Props) {
  const [suzgec, setSuzgec] = useState("");
  if (!aranabilir) {
    return (
      <fieldset className="min-w-0">
        <legend className="mb-1.5 text-sm font-medium">{etiket}</legend>
        <div className="flex flex-wrap gap-2">
          {secenekler.map((s) => (
            <Chip key={s.deger} aktif={secili.includes(s.deger)} onClick={() => degisti(degistir(secili, s.deger))}>{s.ad}</Chip>
          ))}
          {secenekler.length === 0 && <span className="text-sm text-soluk">Seçenek yok</span>}
        </div>
      </fieldset>
    );
  }
  const ad = Object.fromEntries(secenekler.map((s) => [s.deger, s.ad]));
  const gorunen = suzgec ? secenekler.filter((s) => anahtar(s.ad).includes(anahtar(suzgec))) : secenekler;
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium">{etiket}</legend>
      {secili.length > 0 && (
        <div className="mb-2 flex flex-wrap gap-1.5">
          {secili.map((d) => (
            <button key={d} type="button" onClick={() => degisti(secili.filter((x) => x !== d))}
                    className="inline-flex h-9 items-center gap-1 rounded-full bg-yazi pr-2 pl-3 text-sm text-kart"
                    aria-label={`${ad[d] ?? d} seçimini kaldır`}>
              {ad[d] ?? d}<X className="size-3.5" aria-hidden />
            </button>
          ))}
        </div>
      )}
      <Input type="search" placeholder={`${etiket} ara`} aria-label={`${etiket} ara`} value={suzgec}
             onChange={(e) => setSuzgec(e.target.value)} />
      <div className={cn("mt-2 max-h-56 overflow-y-auto rounded-dugme border border-cizgi px-3 py-1")}>
        {gorunen.map((s) => (
          <Checkbox key={s.deger} etiket={s.ad} checked={secili.includes(s.deger)}
                    onChange={() => degisti(degistir(secili, s.deger))} />
        ))}
        {gorunen.length === 0 && <p className="py-3 text-sm text-soluk">Eşleşen seçenek yok.</p>}
      </div>
    </fieldset>
  );
}
