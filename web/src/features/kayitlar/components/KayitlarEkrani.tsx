"use client";

import { Bolum, EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { useKayitlar } from "../hooks";
import { BildirimAyari } from "./BildirimAyari";
import { KayitListesi } from "./KayitListesi";

function EklentiKurulumu() {
  return (
    <Bolum baslik="Eklentiyi kurma" aciklama="Eklenti yalnızca siz tıkladığınızda, ekranda açık olan sayfayı okur ve bu bilgisayardaki sisteme gönderir.">
      <ol className="flex list-decimal flex-col gap-1.5 pl-5">
        <li>Chrome&apos;da <code>chrome://extensions</code> adresini açın, sağ üstten <b>Geliştirici modu</b>nu açın.</li>
        <li><b>Paketlenmemiş öğe yükle</b> deyip proje klasöründeki <code>extension</code> klasörünü seçin.</li>
        <li>Araç çubuğundaki yapboz simgesinden <b>Araba Fiyat Takip - Kaydet</b>&apos;i sabitleyin.</li>
        <li>Aramalar sayfasındaki &quot;arabam.com&apos;da aç&quot; linkiyle sonuç sayfasını açın, eklenti simgesine tıklayıp <b>Kaydet</b> deyin.</li>
        <li>Sonraki sayfalar için sitede sayfa değiştirip yine <b>Kaydet</b> deyin.</li>
      </ol>
    </Bolum>
  );
}

export function KayitlarEkrani() {
  const sorgu = useKayitlar();
  return (
    <div className="flex flex-col gap-4">
      <h1 className="font-baslik text-3xl font-bold tracking-tight">Kayıtlar</h1>
      <BildirimAyari />
      {sorgu.isPending ? <Skeleton className="h-40 rounded-kart" /> : sorgu.isError ? <HataKutusu hata={sorgu.error} /> :
       sorgu.data.length === 0 ? <EmptyState baslik="Henüz kayıt yok" aciklama="Eklentiyle bir sonuç sayfasını kaydedin; kurulum aşağıda." /> :
       <KayitListesi kayitlar={sorgu.data} />}
      <EklentiKurulumu />
    </div>
  );
}
