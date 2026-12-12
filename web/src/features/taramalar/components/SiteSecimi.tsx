"use client";

import { Card, Checkbox, HataKutusu, Skeleton } from "@/shared/ui";
import { useSiteAc, useTaramaAyarlari } from "../hooks";
import { SITE_ADLARI } from "../types";

/** Hangi sitelerin taranacağı (genel ayar); tik değişince hemen kaydedilir. */
export function SiteSecimi() {
  const ayar = useTaramaAyarlari();
  const ac = useSiteAc();
  if (ayar.isPending) return <Skeleton className="h-24 rounded-kart" />;
  if (ayar.isError) return <HataKutusu hata={`Tarama ayarları alınamadı: ${ayar.error.message}`} />;
  const siteler = ayar.data.siteler;
  const hicbiri = Object.keys(SITE_ADLARI).every((s) => !siteler[s]);
  return (
    <Card as="section" aria-labelledby="site-secimi-baslik" className="flex flex-col gap-1 p-4 sm:px-5">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-1">
        <h2 id="site-secimi-baslik" className="font-semibold">Taranacak siteler</h2>
        {Object.keys(SITE_ADLARI).map((s) => (
          <Checkbox key={s} etiket={SITE_ADLARI[s]} checked={siteler[s] ?? false}
                    onChange={(e) => ac.mutate({ site: s, acik: e.target.checked })} />
        ))}
      </div>
      <p className={hicbiri ? "text-sm text-kirmizi" : "text-sm text-soluk"}>
        {hicbiri ? "Hiçbir site taranmıyor; programlı ve elle tarama yapılmaz."
          : "Kapalı sitede programlı ve elle tarama yapılmaz. Tüm aramalar için geçerlidir."}
      </p>
      {ac.isError && <HataKutusu hata={`Kaydedilemedi: ${ac.error.message}`} className="mt-2" />}
    </Card>
  );
}
