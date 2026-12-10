"use client";

import Link from "next/link";
import { useHasarTercihi, useHasarTercihiKaydet } from "@/features/ayarlar";
import { hasarTercihineEkle, type HasarTercihi } from "@/shared/lib/hasar";
import { Button, HataKutusu } from "@/shared/ui";

/** Cümledeki hasar isteklerini gösterir; onaylanırsa tüm listeye uygulanan hasar tercihine ekler. */
export function HasarOnerisi({ oneri, aciklamalar }: { oneri: Partial<HasarTercihi>; aciklamalar: string[] }) {
  const tercih = useHasarTercihi();
  const kaydet = useHasarTercihiKaydet();
  return (
    <div className="mt-3 rounded-kart border border-cizgi p-3 text-sm">
      <p>Hasar istekleri: {aciklamalar.join(", ")}.</p>
      <p className="mt-1 text-soluk">
        Bunlar arama filtresi değil; tüm aramalardaki ilanlara uygulanan hasar tercihlerinize eklenir.
      </p>
      {kaydet.isSuccess ? (
        <p className="mt-2">
          Hasar tercihleri güncellendi.{" "}
          <Link href="/ayarlar#hasar-tercihleri" className="underline underline-offset-2">Ayarlarda gör</Link>
        </p>
      ) : (
        <Button className="mt-2" disabled={!tercih.data} yukleniyor={kaydet.isPending}
                onClick={() => tercih.data && kaydet.mutate(hasarTercihineEkle(tercih.data, oneri))}>
          Hasar tercihlerine ekle
        </Button>
      )}
      {(kaydet.isError || tercih.isError) && <HataKutusu hata={kaydet.error ?? tercih.error} className="mt-2" />}
    </div>
  );
}
