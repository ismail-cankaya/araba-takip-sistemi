"use client";

import Link from "next/link";
import { km, tarihSaat, tl } from "@/shared/lib/bicim";
import { Badge, Bolum, Button, EmptyState, HataKutusu, PiyasaRozeti, Skeleton } from "@/shared/ui";
import { useOzetler, useOzetOlustur } from "../hooks";
import type { GunlukOzet, OzetIlani } from "../types";

const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
function gunAdi(iso: string) {
  const [y, a, g] = iso.split("-").map(Number);
  return `${g} ${AYLAR[a - 1]} ${y}`;
}

function IlanSatiri({ i, dusus }: { i: OzetIlani; dusus?: boolean }) {
  return (
    <li className="flex flex-col gap-1 border-b border-cizgi py-2.5 last:border-0">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <Link href={`/ilanlar/${i.id}`} className="font-semibold text-plaka hover:underline">{i.ad}{i.yil ? ` ${i.yil}` : ""}</Link>
        {i.yeni && <Badge ton="yeni">Yeni</Badge>}
        <PiyasaRozeti sapma={i.sapma} />
      </div>
      <p className="rakam text-sm">
        {i.km != null && <span className="text-soluk">{km(i.km)} · </span>}
        {dusus && i.eski != null
          ? <><span className="text-soluk line-through">{tl(i.eski)}</span> <b>{tl(i.fiyat)}</b>{" "}
              <span className="text-dusus">(%{String(i.dusus_yuzde).replace(".", ",")})</span></>
          : <b>{tl(i.fiyat)}</b>}
      </p>
      {i.uyarilar.length > 0 && <p className="text-sm text-turuncu">{i.uyarilar.join(" · ")}</p>}
    </li>
  );
}

function OzetKarti({ o }: { o: GunlukOzet }) {
  const v = o.veri;
  return (
    <Bolum baslik={gunAdi(o.tarih)} aciklama={`${o.gonderildi ? "Bildirim gönderildi" : "Bildirim gönderilmedi"} · ${tarihSaat(o.zaman)}`}>
      {!v.kayit.adet ? <p className="text-soluk">Bu gün kayıt yapılmadı.</p> : (
        <div className="flex flex-col gap-3">
          <p>{v.kayit.adet} kayıt ({v.kayit.aramalar.join(", ")}), {v.yeni} yeni ilan, {v.dusen_sayisi} fiyat düşüşü.</p>
          {v.firsatlar.length > 0 && (
            <div>
              <h3 className="font-baslik font-semibold">Piyasanın altında ({v.firsat_sayisi})</h3>
              <ul>{v.firsatlar.map((i) => <IlanSatiri key={i.id} i={i} />)}</ul>
            </div>
          )}
          {v.dusenler.length > 0 && (
            <div>
              <h3 className="font-baslik font-semibold">Fiyatı düşenler ({v.dusen_sayisi})</h3>
              <ul>{v.dusenler.map((i) => <IlanSatiri key={i.id} i={i} dusus />)}</ul>
            </div>
          )}
          {o.yorum && <p className="rounded-dugme bg-zemin p-3"><b>Yorum:</b> {o.yorum}</p>}
          {o.yorum_kaynagi && <p className="text-sm text-soluk">Yorum: {o.yorum_kaynagi}</p>}
        </div>
      )}
    </Bolum>
  );
}

export function OzetEkrani() {
  const ozetler = useOzetler();
  const olustur = useOzetOlustur();
  return (
    <div className="flex flex-col gap-4">
      <div>
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Günlük özet</h1>
        <p className="mt-1 max-w-3xl text-soluk">
          Her akşam günün kayıtlarından bir özet hazırlanır ve Telegram ya da telefon bildirimi olarak gönderilir. Sayılar ilanlardan hesaplanır;
          yorum, yapay zekânın kısa önerisidir ve içinde ilanlarda olmayan bir sayı geçerse gösterilmez.
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button varyant="birincil" disabled={olustur.isPending} yukleniyor={olustur.isPending && olustur.variables === false}
                onClick={() => olustur.mutate(false)}>Bugünün özetini oluştur</Button>
        <Button disabled={olustur.isPending} yukleniyor={olustur.isPending && olustur.variables === true}
                onClick={() => olustur.mutate(true)}>Oluştur ve gönder</Button>
      </div>
      {olustur.isError && <HataKutusu hata={olustur.error} />}
      {ozetler.isPending ? <Skeleton className="h-48 rounded-kart" /> : ozetler.isError ? <HataKutusu hata={ozetler.error} /> :
       ozetler.data.length === 0 ? <EmptyState baslik="Henüz özet yok" aciklama="Yukarıdaki düğmeyle bugünün özetini oluşturabilirsiniz." /> :
       ozetler.data.map((o) => <OzetKarti key={o.tarih} o={o} />)}
    </div>
  );
}
