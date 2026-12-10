"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useMemo } from "react";
import { sayi } from "@/shared/lib/bicim";
import { useYerelDeger } from "@/shared/lib/yerel";
import { Button, dugmeSinifi, EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { filtreyiOku, filtreyiYaz, type IlanFiltresi } from "../filtre";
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

export function IlanlarEkrani() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const filtre = useMemo(() => filtreyiOku(new URLSearchParams(params.toString())), [params]);
  const [gorunum, setGorunum] = useYerelDeger<"kart" | "tablo">("ilanlar-gorunum", "kart");
  const sorgu = useIlanlar(filtre);
  const liste = filtreyiYaz(filtre);

  const degistir = useCallback((d: Partial<IlanFiltresi>) => {
    const yeni = filtreyiYaz({ ...filtreyiOku(new URLSearchParams(window.location.search)), ...d });
    router.replace(yeni ? `${pathname}?${yeni}` : pathname, { scroll: false });
  }, [router, pathname]);

  const ilanlar = sorgu.data?.pages.flatMap((s) => s.ogeler) ?? [];
  const toplam = sorgu.data?.pages[0]?.toplam;
  const kisiselVar = ilanlar.some((i) => i.kisisel_puan != null);

  return (
    <div className="flex flex-col gap-4">
      <header className="flex items-baseline justify-between gap-3">
        <h1 className="font-baslik text-3xl font-bold tracking-tight">İlanlar</h1>
        {toplam != null && <span className="rakam text-soluk">{sayi(toplam)} ilan</span>}
      </header>
      <IlanFiltreleri filtre={filtre} degistir={degistir} kisiselVar={kisiselVar} gorunum={gorunum} setGorunum={setGorunum} />
      {sorgu.isPending ? <Yukleniyor /> : sorgu.isError ? (
        <HataKutusu hata={sorgu.error} />
      ) : ilanlar.length === 0 ? (
        <BosDurum filtre={filtre} sifirla={() => router.replace(pathname, { scroll: false })} />
      ) : (
        <>
          <div className={gorunum === "tablo" ? "lg:hidden" : undefined}>
            <ul className="grid gap-3 lg:grid-cols-2 2xl:grid-cols-3">
              {ilanlar.map((i) => <li key={i.id}><IlanKarti ilan={i} liste={liste} /></li>)}
            </ul>
          </div>
          {gorunum === "tablo" && <div className="hidden lg:block"><IlanTablosu ilanlar={ilanlar} liste={liste} /></div>}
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

