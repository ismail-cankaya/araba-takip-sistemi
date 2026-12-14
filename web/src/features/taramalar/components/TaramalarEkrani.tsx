"use client";

import Link from "next/link";
import { dugmeSinifi, EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { useTaramalar } from "../hooks";
import { AKTIF_DURUMLAR } from "../types";
import { AnalizKuyrugu } from "./AnalizKuyrugu";
import { EksikDetaylar } from "./EksikDetaylar";
import { IsKarti } from "./IsKarti";
import { TaramaGecmisi } from "./TaramaGecmisi";

export function TaramalarEkrani() {
  const sorgu = useTaramalar(100);
  const isler = sorgu.data ?? [];
  const aktif = isler.filter((i) => AKTIF_DURUMLAR.includes(i.durum)).sort((a, b) => a.planlanan.localeCompare(b.planlanan));
  const gecmis = isler.filter((i) => !AKTIF_DURUMLAR.includes(i.durum));
  return (
    <div className="flex flex-col gap-4">
      <header className="flex items-center justify-between gap-3">
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Taramalar</h1>
        <Link href="/ayarlar" className={dugmeSinifi("ikincil")}>Tarama ayarları</Link>
      </header>
      {sorgu.isPending ? <Skeleton className="h-40 rounded-kart" /> : sorgu.isError ? <HataKutusu hata={sorgu.error} /> : (
        <>
          <section aria-label="Çalışan ve sıradaki taramalar" className="flex flex-col gap-3">
            {aktif.length === 0 ? (
              <EmptyState baslik="Şu an tarama yok" aciklama="Çalışan ya da sırada bekleyen tarama yok. Aramalar sayfasından elle başlatabilirsiniz."
                          eylem={<Link href="/aramalar" className={dugmeSinifi("ikincil")}>Aramalara git</Link>} />
            ) : <div className="grid gap-3 xl:grid-cols-2">{aktif.map((i) => <IsKarti key={i.id} is={i} />)}</div>}
          </section>
          <EksikDetaylar />
          <AnalizKuyrugu />
          <section aria-labelledby="gecmis-baslik" className="flex flex-col gap-3">
            <h2 id="gecmis-baslik" className="font-baslik text-xl font-bold">Geçmiş</h2>
            {gecmis.length === 0 ? <p className="text-soluk">Henüz biten tarama yok.</p> : <TaramaGecmisi isler={gecmis} />}
          </section>
        </>
      )}
    </div>
  );
}
