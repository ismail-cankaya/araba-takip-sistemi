"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore, type KeyboardEvent, type ReactNode } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { LayoutGrid } from "lucide-react";
import { IlanlarEkrani, type IlanFiltresi } from "@/features/ilanlar";
import { sayi, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { useYerelDeger } from "@/shared/lib/yerel";
import { EmptyState, HataKutusu, Sheet, Skeleton } from "@/shared/ui";
import { degisimMetni, degisimRengi } from "../degisim";
import { useMarkaModelleri, useMarkaOzetleri } from "../hooks";
import type { MarkaOzeti, MarkaOzetSatiri } from "../types";
import { KartIzgarasi, PiyasaKarti } from "./Kartlar";
import { MarkaIzgarasi, type MarkaSiralamasi } from "./MarkaIzgarasi";
import { MarkaLogosu } from "./MarkaLogosu";

type Sekme = { anahtar: string | null; ad: string; adet: number };

/** "Tüm ilanlar" ve ilan sayısına göre markalar; seçim adreste (`?marka=`). Klavyeyle oklarla gezilir. */
export function MarkaSekmeleri({ secili, sekmeler, sec, bas }: {
  secili: string | null; sekmeler: Sekme[]; sec: (marka: string | null) => void; bas?: ReactNode;
}) {
  const serit = useRef<HTMLDivElement>(null);
  // adresten gelen marka şeridin dışında kalmasın (son bakılanlar sırayı değiştirince de)
  const sira = sekmeler.map((s) => s.anahtar).join(",");
  useEffect(() => {
    serit.current?.querySelector<HTMLElement>('[aria-selected="true"]')
      ?.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  }, [secili, sira]);
  function tus(e: KeyboardEvent, i: number) {
    const n = sekmeler.length;
    const hedef = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
    if (hedef === undefined) return;
    e.preventDefault();
    sec(sekmeler[hedef].anahtar);
    (e.currentTarget.parentElement?.children[hedef] as HTMLElement | undefined)?.focus();
  }
  return (
    <div className="-mx-4 flex items-center gap-1.5 px-4 sm:-mx-6 sm:px-6 lg:mx-0 lg:px-0">
    {bas}
    <div ref={serit} role="tablist" aria-label="Markalar"
         className="flex min-w-0 flex-1 gap-1.5 overflow-x-auto pb-1 [scrollbar-width:none]">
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

const SON_ANAHTAR = "ilanlar-son-markalar";
const SON_ADET = 3;

/** Son bakılan markalar (en yenisi önce), tarayıcıda saklanır. */
function useSonMarkalar(): [string[], (m: string) => void] {
  const [ham, yaz] = useYerelDeger<string>(SON_ANAHTAR, "");
  const liste = ham ? ham.split(",").filter(Boolean) : [];
  const ekle = useCallback((m: string) => {
    const onceki = (localStorage.getItem(SON_ANAHTAR) ?? "").split(",").filter(Boolean);
    const yeni = [m, ...onceki.filter((x) => x !== m)].slice(0, SON_ADET).join(",");
    if (yeni !== onceki.join(",")) yaz(yeni);
  }, [yaz]);
  return [liste, ekle];
}

function useSiralama() {
  return useYerelDeger<MarkaSiralamasi>("ilanlar-marka-siralamasi", "adet");
}

const TELEFON = "(max-width: 639px)";
function useTelefon() {
  return useSyncExternalStore(
    (f) => { const m = window.matchMedia?.(TELEFON); m?.addEventListener("change", f); return () => m?.removeEventListener("change", f); },
    () => window.matchMedia?.(TELEFON).matches ?? false, () => false);
}

/** "Tüm markalar": masaüstünde şeridin altında açılan panel, telefonda alttan açılan sayfa. */
function MarkalarPaneli({ acik, kapat, children }: { acik: boolean; kapat: () => void; children: ReactNode }) {
  const telefon = useTelefon();
  if (telefon) return <Sheet acik={acik} onKapat={kapat} baslik="Markalar">{children}</Sheet>;
  if (!acik) return null;
  return (
    <section id="markalar-paneli" aria-label="Tüm markalar" className="rounded-kart border border-cizgi bg-zemin p-3 sm:p-4">
      {children}
    </section>
  );
}

function PiyasaUstu({ filtre, degistir }: { filtre: IlanFiltresi; degistir: (d: Partial<IlanFiltresi>) => void }) {
  const ozet = useMarkaOzetleri();
  const [son, sonaEkle] = useSonMarkalar();
  const [siralama, setSiralama] = useSiralama();
  const [panel, setPanel] = useState(false);
  const marka = filtre.marka_anahtar;
  const sec = (m: string | null) => {
    setPanel(false);
    degistir({ marka_anahtar: m, model_anahtar: null, yil: null, liste: m == null });
  };
  const firsatlar = () => degistir({ durum: "firsat" });
  const satir = ozet.data?.markalar.find((m) => m.marka_anahtar === marka);
  useEffect(() => { if (satir) sonaEkle(satir.marka_anahtar); }, [satir, sonaEkle]);
  if (ozet.isError) return <HataKutusu hata={ozet.error} />;
  if (ozet.isPending) return <Skeleton className="h-28 rounded-kart" />;
  const { toplam, markalar } = ozet.data;
  const sekme = (m: (typeof markalar)[number]): Sekme => ({ anahtar: m.marka_anahtar, ad: m.marka ?? m.marka_anahtar, adet: m.adet });
  // son bakılan markalar şeridin başında, kalanlar ilan sayısına göre
  const sabit = son.map((a) => markalar.find((m) => m.marka_anahtar === a)).filter((m) => m != null);
  const sekmeler: Sekme[] = [{ anahtar: null, ad: "Tüm ilanlar", adet: toplam.adet }, ...sabit.map(sekme),
    ...markalar.filter((m) => !son.includes(m.marka_anahtar)).map(sekme)];
  return (
    <div className="flex flex-col gap-4">
      <MarkaSekmeleri secili={marka}
                      sekmeler={marka && !satir ? [...sekmeler, { anahtar: marka, ad: marka, adet: 0 }] : sekmeler}
                      sec={sec}
                      bas={
                        <button type="button" onClick={() => setPanel((a) => !a)} aria-expanded={panel}
                                aria-controls="markalar-paneli"
                                className={cn("mb-1 flex h-10 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-[15px] font-medium",
                                              panel ? "border-yazi bg-zemin" : "border-cizgi bg-kart hover:border-soluk")}>
                          <LayoutGrid className="size-4" aria-hidden />Tüm markalar
                        </button>
                      } />
      <MarkalarPaneli acik={panel} kapat={() => setPanel(false)}>
        <MarkaIzgarasi ozet={ozet.data} secili={marka} sec={sec} siralama={siralama} setSiralama={setSiralama} />
      </MarkalarPaneli>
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

/** İlk giriş: kare marka kartları; seçim adrese yazılır (geri tuşu ızgaraya döner). */
function MarkaSecimi() {
  const router = useRouter();
  const ozet = useMarkaOzetleri();
  const [siralama, setSiralama] = useSiralama();
  const sec = (m: string | null) => router.push(m ? `/ilanlar?${new URLSearchParams({ marka: m })}` : "/ilanlar?liste=1");
  return (
    <div className="flex flex-col gap-4">
      <header className="flex items-baseline justify-between gap-3">
        <h1 className="font-baslik text-3xl font-bold tracking-tight">İlanlar</h1>
        {ozet.data && <span className="rakam text-soluk">{sayi(ozet.data.toplam.adet)} ilan</span>}
      </header>
      <p className="text-soluk">Bir marka seçin ya da tüm ilanlara bakın.</p>
      {ozet.isError ? <HataKutusu hata={ozet.error} /> : ozet.isPending ? <Skeleton className="h-64 rounded-kart" /> : (
        <MarkaIzgarasi ozet={ozet.data} secili={undefined} sec={sec} siralama={siralama} setSiralama={setSiralama} />
      )}
    </div>
  );
}

/**
 * İlanlar sekmesi. Adreste hiçbir seçim yoksa kare marka kartları açılır; "Tüm ilanlar" ya da bir marka seçilince
 * şerit, özet ya da marka piyasası ve altta liste gelir.
 */
export function IlanlarVePiyasa() {
  const params = useSearchParams();
  if (params.toString() === "") return <MarkaSecimi />;
  return <IlanlarEkrani ust={(filtre, degistir) => <PiyasaUstu filtre={filtre} degistir={degistir} />} />;
}
