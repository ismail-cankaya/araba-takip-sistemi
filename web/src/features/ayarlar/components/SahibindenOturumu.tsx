"use client";

import { ExternalLink } from "lucide-react";
import Link from "next/link";
import { CANLI_GORUNUM } from "@/features/taramalar";
import { tarihSaat } from "@/shared/lib/bicim";
import { Bolum, Button, dugmeSinifi, HataKutusu, Ozellikler } from "@/shared/ui";
import { useGirisBaslat, useOturum } from "../hooks";

export function SahibindenOturumu() {
  const o = useOturum();
  const giris = useGirisBaslat();
  const s = o.data?.sahibinden;
  return (
    <Bolum baslik="sahibinden.com oturumu">
      {s && (
        <Ozellikler className="mb-4" satirlar={[
          ["Otomatik giriş bilgisi", s.bilgiler_var ? "var (.env)" : "yok: .env'e SAHIBINDEN_EPOSTA ve SAHIBINDEN_SIFRE yazılabilir"],
          ["Son başarılı giriş", tarihSaat(s.son_giris)],
          ["Son otomatik deneme", tarihSaat(s.son_deneme)],
          ...(s.basarisiz ? [["Durum", <span key="d" className="text-kirmizi">Son otomatik giriş başarısız; bir kez canlı görünümden elle giriş yapın.</span>] as [string, React.ReactNode]] : []),
        ]} />
      )}
      {o.isError && <HataKutusu hata={o.error} className="mb-3" />}
      <p className="text-sm text-soluk">
        sahibinden.com zaman zaman &quot;Gerçek kişi olduğunuzu doğrulayın&quot; kutusu gösterir. Sistem bu kutuya tıklamaz: böyle bir
        durumda telefonunuza bildirim gelir, canlı görünümden kutuyu siz işaretlersiniz.
      </p>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button varyant="birincil" yukleniyor={giris.isPending} onClick={() => giris.mutate()}>sahibinden&apos;e giriş yap</Button>
        <a href={CANLI_GORUNUM} target="_blank" rel="noreferrer" className={dugmeSinifi("ikincil")}>
          Canlı görünüm<ExternalLink className="size-4" aria-hidden />
        </a>
        <Link href="/taramalar" className={dugmeSinifi("hayalet")}>Taramalar</Link>
      </div>
      {giris.isSuccess && <p role="status" className="mt-2 text-sm text-dusus">Giriş işi sıraya eklendi. Tarayıcı açılınca canlı görünümden takip edin.</p>}
      {giris.isError && <HataKutusu hata={giris.error} className="mt-2" />}
    </Bolum>
  );
}
