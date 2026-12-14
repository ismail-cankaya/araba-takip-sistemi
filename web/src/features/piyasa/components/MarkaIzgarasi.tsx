"use client";

import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import { sayi, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { degisimMetni, degisimRengi } from "../degisim";
import type { MarkaOzeti, MarkaOzetleri, MarkaOzetSatiri } from "../types";
import { MarkaLogosu } from "./MarkaLogosu";

export type MarkaSiralamasi = "adet" | "ad";

function Degisim({ o }: { o: MarkaOzeti }) {
  if (o.degisim_7 == null) return <span className="text-soluk">7 günde veri az</span>;
  return <span><span className={degisimRengi(o.degisim_7)}>{degisimMetni(o.degisim_7)}</span> <span className="text-soluk">7 günde</span></span>;
}

function FirsatRozeti({ adet }: { adet: number }) {
  if (!adet) return null;
  return (
    <span className="rakam shrink-0 rounded-full bg-dusus-zemin px-2 py-0.5 text-xs font-semibold text-dusus">
      {sayi(adet)} fırsat
    </span>
  );
}

const KART = `relative flex h-full w-full flex-col rounded-kart border bg-kart p-3 text-left shadow-kart transition-colors
              hover:border-soluk focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-yazi sm:p-4`;

function MarkaKarti({ s, secili, sec }: { s: MarkaOzetSatiri; secili: boolean; sec: () => void }) {
  const ad = s.marka ?? s.marka_anahtar;
  return (
    <li className="aspect-square">
      <button type="button" onClick={sec} aria-current={secili || undefined}
              aria-label={`${ad}: ${sayi(s.adet)} ilan${s.firsat ? `, ${sayi(s.firsat)} fırsat` : ""}`}
              className={cn(KART, "justify-between gap-1", secili ? "border-yazi" : "border-cizgi")}>
        <span className="flex items-start justify-between gap-1">
          <MarkaLogosu anahtar={s.marka_anahtar} ad={ad} dekoratif boyut="orta" />
          <FirsatRozeti adet={s.firsat} />
        </span>
        <span className="flex min-w-0 flex-col">
          <span className="truncate font-baslik text-base font-semibold sm:text-lg">{ad}</span>
          <span className="rakam truncate text-sm text-soluk">{sayi(s.adet)} ilan</span>
          <span className="rakam truncate text-sm font-semibold">{s.medyan_fiyat == null ? "—" : tl(s.medyan_fiyat)}</span>
          <span className="rakam truncate text-xs sm:text-sm"><Degisim o={s} /></span>
        </span>
      </button>
    </li>
  );
}

/**
 * Kare marka kartları; en başta iki sütunluk "Tüm ilanlar" kartı. Üstte marka arama kutusu ve sıralama.
 * Kartta logo, ilan sayısı, ortalama (medyan) fiyat, 7 günlük değişim; fırsatı olan markada rozet.
 */
export function MarkaIzgarasi({ ozet, secili, sec, siralama, setSiralama }: {
  ozet: MarkaOzetleri; secili: string | null | undefined; sec: (marka: string | null) => void;
  siralama: MarkaSiralamasi; setSiralama: (s: MarkaSiralamasi) => void;
}) {
  const [aranan, setAranan] = useState("");
  const markalar = useMemo(() => {
    const q = aranan.trim().toLocaleLowerCase("tr");
    const ad = (m: MarkaOzetSatiri) => m.marka ?? m.marka_anahtar;
    return ozet.markalar
      .filter((m) => !q || ad(m).toLocaleLowerCase("tr").includes(q) || m.marka_anahtar.includes(q))
      .sort(siralama === "ad" ? (a, b) => ad(a).localeCompare(ad(b), "tr") : (a, b) => b.adet - a.adet);
  }, [ozet.markalar, aranan, siralama]);
  const t = ozet.toplam;
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <label className="relative min-w-0 flex-1 basis-48">
          <span className="sr-only">Marka ara</span>
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-soluk" aria-hidden />
          <input type="search" value={aranan} onChange={(e) => setAranan(e.target.value)} placeholder="Marka ara"
                 className="h-10 w-full rounded-dugme border border-cizgi bg-kart pr-3 pl-9 text-[15px]" />
        </label>
        <div role="group" aria-label="Sıralama" className="flex shrink-0 rounded-dugme border border-cizgi bg-kart p-0.5">
          {([["adet", "İlan sayısı"], ["ad", "Ad"]] as const).map(([k, etiket]) => (
            <button key={k} type="button" aria-pressed={siralama === k} onClick={() => setSiralama(k)}
                    className={cn("h-9 rounded-[10px] px-3 text-sm",
                                  siralama === k ? "bg-yazi font-semibold text-kart" : "text-soluk hover:text-yazi")}>
              {etiket}
            </button>
          ))}
        </div>
      </div>
      <ul aria-label="Markalar" className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 sm:gap-3 md:grid-cols-4 xl:grid-cols-6">
        {!aranan.trim() && (
          <li className="col-span-2">
            <button type="button" onClick={() => sec(null)} aria-current={secili === null || undefined}
                    className={cn(KART, "justify-between gap-2", secili === null ? "border-yazi" : "border-cizgi")}>
              <span>
                <span className="block font-baslik text-xl font-bold sm:text-2xl">Tüm ilanlar</span>
                <span className="rakam block text-sm text-soluk">{sayi(t.adet)} ilan · {sayi(ozet.markalar.length)} marka</span>
              </span>
              <span className="rakam flex flex-col gap-0.5">
                <span className="font-baslik text-xl font-bold sm:text-2xl">{t.medyan_fiyat == null ? "—" : tl(t.medyan_fiyat)}</span>
                <span className="text-sm"><Degisim o={t} /></span>
                {t.firsat > 0 && <span className="text-sm font-medium text-dusus">{sayi(t.firsat)} fırsat</span>}
              </span>
            </button>
          </li>
        )}
        {markalar.map((m) => (
          <MarkaKarti key={m.marka_anahtar} s={m} secili={secili === m.marka_anahtar} sec={() => sec(m.marka_anahtar)} />
        ))}
      </ul>
      {markalar.length === 0 && <p className="text-soluk">“{aranan.trim()}” ile eşleşen marka yok.</p>}
    </div>
  );
}
