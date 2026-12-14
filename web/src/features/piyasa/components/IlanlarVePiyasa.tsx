"use client";

import { useEffect, useRef, type KeyboardEvent, type ReactNode } from "react";
import { IlanlarEkrani, type IlanFiltresi } from "@/features/ilanlar";
import { sayi, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { degisimMetni, degisimRengi } from "../degisim";
import { useMarkaModelleri, useMarkaOzetleri } from "../hooks";
import type { MarkaOzeti, MarkaOzetSatiri } from "../types";
import { KartIzgarasi, PiyasaKarti } from "./Kartlar";
import { MarkaLogosu } from "./MarkaLogosu";

type Sekme = { anahtar: string | null; ad: string; adet: number };

/** "Tüm ilanlar" ve ilan sayısına göre markalar; seçim adreste (`?marka=`). Klavyeyle oklarla gezilir. */
export function MarkaSekmeleri({ secili, sekmeler, sec }: {
  secili: string | null; sekmeler: Sekme[]; sec: (marka: string | null) => void;
}) {
  const serit = useRef<HTMLDivElement>(null);
  // adresten gelen marka şeridin dışında kalmasın
  useEffect(() => {
    serit.current?.querySelector<HTMLElement>('[aria-selected="true"]')
      ?.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  }, [secili]);
  function tus(e: KeyboardEvent, i: number) {
    const n = sekmeler.length;
    const hedef = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
    if (hedef === undefined) return;
    e.preventDefault();
    sec(sekmeler[hedef].anahtar);
    (e.currentTarget.parentElement?.children[hedef] as HTMLElement | undefined)?.focus();
  }
  return (
    <div ref={serit} role="tablist" aria-label="Markalar"
         className="-mx-4 flex gap-1.5 overflow-x-auto px-4 pb-1 [scrollbar-width:none] sm:-mx-6 sm:px-6 lg:mx-0 lg:px-0">
      {sekmeler.map((s, i) => {
        const aktif = s.anahtar === secili;
        return (
          <button key={s.anahtar ?? "tumu"} type="button" role="tab" aria-selected={aktif} tabIndex={aktif ? 0 : -1}
                  aria-controls="marka-paneli" onClick={() => sec(s.anahtar)} onKeyDown={(e) => tus(e, i)}
                  className={cn("flex h-10 shrink-0 items-center gap-2 rounded-full border px-3.5 text-[15px] whitespace-nowrap",
                                aktif ? "border-yazi bg-yazi font-semibold text-kart"
                                      : "border-cizgi bg-kart text-yazi hover:border-soluk")}>
            {s.anahtar && <MarkaLogosu anahtar={s.anahtar} ad={s.ad} dekoratif boyut="mini"
                                       className={cn(aktif && "text-kart! [&>span]:bg-kart")} />}
            <span>{s.ad}</span>
            <span className={cn("rakam text-sm", aktif ? "text-kart/75" : "text-soluk")}>{sayi(s.adet)}</span>
          </button>
        );
      })}
    </div>
  );
}

function Kutucuk({ ad, children, alt }: { ad: string; children: ReactNode; alt?: ReactNode }) {
  return (
    <div className="min-w-0 rounded-kart border border-cizgi bg-kart px-4 py-3 shadow-kart">
      <p className="text-sm text-soluk">{ad}</p>
      <p className="rakam font-baslik text-2xl font-bold">{children}</p>
      {alt && <p className="rakam text-sm">{alt}</p>}
    </div>
  );
}

/** Toplam ilan, ortalama (medyan) fiyat ve değişimi, fırsat sayısı. Fırsat kutusu listeyi fırsatlara süzer. */
export function OzetSeridi({ o, firsatlar }: { o: MarkaOzeti; firsatlar: () => void }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      <Kutucuk ad="Toplam ilan" alt={<span className="text-soluk">{sayi(o.aktif_adet)} yayında</span>}>{sayi(o.adet)}</Kutucuk>
      <Kutucuk ad="Ortalama fiyat"
               alt={o.degisim_7 == null ? <span className="text-soluk">Değişim için veri az</span>
                    : <span className={degisimRengi(o.degisim_7)}>{degisimMetni(o.degisim_7)} <span className="text-soluk">7 günde</span></span>}>
        {tl(o.medyan_fiyat)}
      </Kutucuk>
      <button type="button" onClick={firsatlar} className="col-span-2 text-left sm:col-span-1">
        <Kutucuk ad="Fırsat" alt={<span className="text-plaka">Fırsatları göster</span>}>{sayi(o.firsat)}</Kutucuk>
      </button>
    </div>
  );
}

/** Seçili markanın piyasası: özet ve model kartları (eski Piyasa marka ekranı). */
function MarkaPiyasasi({ satir, firsatlar }: { satir: MarkaOzetSatiri; firsatlar: () => void }) {
  const modeller = useMarkaModelleri(satir.marka_anahtar);
  const ad = satir.marka ?? satir.marka_anahtar;
  return (
    <section aria-label={`${ad} piyasası`} className="flex flex-col gap-3">
      <div className="flex items-center gap-3">
        <MarkaLogosu anahtar={satir.marka_anahtar} ad={ad} className="size-12" />
        <div className="min-w-0">
          <h2 className="font-baslik text-2xl font-bold tracking-tight">{ad}</h2>
          <p className="rakam text-sm text-soluk">
            {sayi(satir.model_sayisi)} model
            {satir.degisim_30 != null && <> · 30 günde{" "}
              <span className={degisimRengi(satir.degisim_30)}>{degisimMetni(satir.degisim_30)}</span></>}
          </p>
        </div>
      </div>
      <OzetSeridi o={satir} firsatlar={firsatlar} />
      {modeller.isError ? <HataKutusu hata={modeller.error} /> : modeller.isPending ? <Skeleton className="h-32 rounded-kart" /> : (
        <KartIzgarasi>
          {modeller.data.map((m) => (
            <PiyasaKarti key={m.model_anahtar}
                         href={`/piyasa/${encodeURIComponent(m.marka_anahtar)}/${encodeURIComponent(m.model_anahtar)}`}
                         baslik={m.model ?? m.model_anahtar} alt={`${sayi(m.adet)} ilan · fiyat grafiği ve fırsatlar`} />
          ))}
        </KartIzgarasi>
      )}
      <h2 className="mt-2 font-baslik text-xl font-bold">{ad} ilanları</h2>
    </section>
  );
}

function PiyasaUstu({ filtre, degistir }: { filtre: IlanFiltresi; degistir: (d: Partial<IlanFiltresi>) => void }) {
  const ozet = useMarkaOzetleri();
  const marka = filtre.marka_anahtar;
  const sec = (m: string | null) => degistir({ marka_anahtar: m, model_anahtar: null, yil: null });
  const firsatlar = () => degistir({ durum: "firsat" });
  if (ozet.isError) return <HataKutusu hata={ozet.error} />;
  if (ozet.isPending) return <Skeleton className="h-28 rounded-kart" />;
  const { toplam, markalar } = ozet.data;
  const satir = markalar.find((m) => m.marka_anahtar === marka);
  const sekmeler: Sekme[] = [{ anahtar: null, ad: "Tüm ilanlar", adet: toplam.adet },
    ...markalar.map((m) => ({ anahtar: m.marka_anahtar, ad: m.marka ?? m.marka_anahtar, adet: m.adet }))];
  return (
    <div className="flex flex-col gap-4">
      <MarkaSekmeleri secili={marka}
                      sekmeler={marka && !satir ? [...sekmeler, { anahtar: marka, ad: marka, adet: 0 }] : sekmeler}
                      sec={sec} />
      <div id="marka-paneli" role="tabpanel" className="flex flex-col gap-4">
        {marka == null ? <OzetSeridi o={toplam} firsatlar={firsatlar} /> : satir ? (
          <MarkaPiyasasi satir={satir} firsatlar={firsatlar} />
        ) : (
          <EmptyState baslik="Bu markada gösterilecek ilan yok"
                      aciklama="Adres eski olabilir ya da ilanlar hasar tercihiniz nedeniyle gizleniyor olabilir." />
        )}
      </div>
    </div>
  );
}

/** İlanlar sekmesi: üstte "Tüm ilanlar" ve marka sekmeleri, seçime göre özet ya da marka piyasası, altta liste. */
export function IlanlarVePiyasa() {
  return <IlanlarEkrani ust={(filtre, degistir) => <PiyasaUstu filtre={filtre} degistir={degistir} />} />;
}
