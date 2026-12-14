"use client";

import Link from "next/link";
import { X } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useMemo, type ReactNode } from "react";
import { sayi } from "@/shared/lib/bicim";
import { useYerelDeger } from "@/shared/lib/yerel";
import { Button, dugmeSinifi, EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { filtreyiOku, filtreyiYaz, VARSAYILAN_FILTRE, type IlanFiltresi } from "../filtre";
import { useIlanlar } from "../hooks";
import { IlanFiltreleri } from "./IlanFiltreleri";
import { IlanKarti } from "./IlanKarti";
import { IlanTablosu } from "./IlanTablosu";

function Yukleniyor() {
  return (
    <div className="grid gap-3 lg:grid-cols-2" aria-busy="true" aria-label="İlanlar yükleniyor">
      {Array.from({ length: 6 }, (_, i) => <Skeleton key={i} className="h-[190px] rounded-kart" />)}
    </div>
  );
}

function BosDurum({ filtre, sifirla }: { filtre: IlanFiltresi; sifirla: () => void }) {
  const filtreli = filtreyiYaz({ ...filtre, siralama: "yeni" }) !== "";
  if (filtreli) {
    return (
      <EmptyState baslik="Bu filtreye uyan ilan yok" aciklama="Filtreleri gevşetin ya da aramayı temizleyin."
                  eylem={<Button onClick={sifirla}>Filtreleri temizle</Button>} />
    );
  }
  return (
    <EmptyState baslik="Henüz ilan yok"
                aciklama="Bir arama tanımlayın; tarama programına göre ya da elle taradığınızda ilanlar burada görünür."
                eylem={<Link href="/aramalar" className={dugmeSinifi("birincil")}>Aramalara git</Link>} />
  );
}

/** Hasar tercihi "gizle" iken listeden çıkarılan ilan sayısı ve bir kerelik gösterme. */
export function HasarGizlenenNotu({ sayi: adet, goster }: { sayi: number; goster: () => void }) {
  if (adet <= 0) return null;
  return (
    <p className="flex flex-wrap items-center gap-x-2 text-sm text-soluk">
      <span>{sayi(adet)} ilan hasar tercihiniz nedeniyle gizlendi</span>
      <button type="button" onClick={goster} className="font-medium text-yazi underline underline-offset-2">Göster</button>
      <Link href="/ayarlar#hasar-tercihleri" className="underline underline-offset-2">Tercihler</Link>
    </p>
  );
}

/** Model sayfasından gelinen model/yıl filtresi; × ile ikisi birden kalkar (marka sekmeyle seçilir, kalır). */
export function AracFiltresiCipi({ filtre, ad, temizle }: { filtre: IlanFiltresi; ad: string | null; temizle: () => void }) {
  if (!filtre.model_anahtar && filtre.yil == null) return null;
  const arac = ad ?? [filtre.marka_anahtar, filtre.model_anahtar].filter(Boolean).join(" ");
  const metin = [arac, filtre.yil != null ? String(filtre.yil) : ""].filter(Boolean).join(" · ");
  return (
    <div className="flex">
      <span className="inline-flex h-9 items-center gap-1 rounded-full border border-yazi bg-yazi pl-4 pr-1 text-sm font-medium text-kart">
        <span>{metin}</span>
        <button type="button" onClick={temizle} aria-label="Filtreyi kaldır"
                className="grid size-7 place-items-center rounded-full hover:bg-white/15">
          <X className="size-4" aria-hidden />
        </button>
      </span>
    </div>
  );
}

type Degistir = (d: Partial<IlanFiltresi>) => void;

/** `ust`: başlıkla filtreler arasına gelen bölüm (ör. marka sekmeleri ve piyasa özeti). */
export function IlanlarEkrani({ ust }: { ust?: (filtre: IlanFiltresi, degistir: Degistir) => ReactNode } = {}) {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const filtre = useMemo(() => filtreyiOku(new URLSearchParams(params.toString())), [params]);
  const [gorunum, setGorunum] = useYerelDeger<"kart" | "tablo">("ilanlar-gorunum", "kart");
  const sorgu = useIlanlar(filtre);

  const degistir = useCallback((d: Partial<IlanFiltresi>) => {
    const yeni = filtreyiYaz({ ...filtreyiOku(new URLSearchParams(window.location.search)), ...d });
    router.replace(yeni ? `${pathname}?${yeni}` : pathname, { scroll: false });
  }, [router, pathname]);

  const ilanlar = sorgu.data?.pages.flatMap((s) => s.ogeler) ?? [];
  const toplam = sorgu.data?.pages[0]?.toplam;
  const gizlenen = sorgu.data?.pages[0]?.hasar_gizlenen ?? 0;
  const kisiselVar = ilanlar.some((i) => i.kisisel_puan != null);

  return (
    <div className="flex flex-col gap-4">
      <header className="flex items-baseline justify-between gap-3">
        <h1 className="font-baslik text-3xl font-bold tracking-tight">İlanlar</h1>
        {toplam != null && <span className="rakam text-soluk">{sayi(toplam)} ilan</span>}
      </header>
      {ust?.(filtre, degistir)}
      <AracFiltresiCipi filtre={filtre} temizle={() => degistir({ model_anahtar: null, yil: null })}
                        ad={filtre.model_anahtar && ilanlar[0] ? [ilanlar[0].marka, ilanlar[0].model].filter(Boolean).join(" ") || null : null} />
      <IlanFiltreleri filtre={filtre} degistir={degistir} kisiselVar={kisiselVar} gorunum={gorunum} setGorunum={setGorunum} />
      <HasarGizlenenNotu sayi={gizlenen} goster={() => degistir({ hasar_gizle: false })} />
      {!filtre.hasar_gizle && (
        <p className="text-sm text-soluk">
          Hasar tercihinize uymayan ilanlar da gösteriliyor.{" "}
          <button type="button" onClick={() => degistir({ hasar_gizle: true })}
                  className="font-medium text-yazi underline underline-offset-2">Yeniden gizle</button>
        </p>
      )}
      {sorgu.isPending ? <Yukleniyor /> : sorgu.isError ? (
        <HataKutusu hata={sorgu.error} />
      ) : ilanlar.length === 0 ? (
        <BosDurum filtre={filtre} sifirla={() => router.replace(`${pathname}?${filtreyiYaz({ ...VARSAYILAN_FILTRE, liste: true })}`, { scroll: false })} />
      ) : (
        <>
          <div className={gorunum === "tablo" ? "lg:hidden" : undefined}>
            <ul className="grid grid-cols-1 gap-3 lg:grid-cols-2 2xl:grid-cols-3">
              {ilanlar.map((i) => <li key={i.id}><IlanKarti ilan={i} /></li>)}
            </ul>
          </div>
          {gorunum === "tablo" && <div className="hidden lg:block"><IlanTablosu ilanlar={ilanlar} /></div>}
          {sorgu.hasNextPage && (
            <Button className="self-center" yukleniyor={sorgu.isFetchingNextPage} onClick={() => sorgu.fetchNextPage()}>
              Daha fazla göster
            </Button>
          )}
          {sorgu.isFetchNextPageError && <HataKutusu hata="Sonraki ilanlar alınamadı; yeniden deneyin." />}
        </>
      )}
    </div>
  );
}

