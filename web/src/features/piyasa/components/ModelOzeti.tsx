"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { TriangleAlert } from "lucide-react";
import { sayi, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { Bolum, Chip, ChipGrubu, dugmeSinifi, EmptyState, HataKutusu, Skeleton } from "@/shared/ui";
import { useMarkaModelleri, useModelOzeti } from "../hooks";
import type { ModelOzetVerisi, YilBandi } from "../types";
import { EgilimBolumu, Kutucuk } from "./EgilimBolumu";
import { FirsatListesi } from "./FirsatListesi";
import { HaftalikGrafik } from "./HaftalikGrafik";
import { GeriBaglantisi } from "./ModelListesi";
import { YilFiyatGrafigi } from "./YilFiyatGrafigi";

function AzVeriUyarisi({ children }: { children: React.ReactNode }) {
  return (
    <p role="note" className="flex items-start gap-2 rounded-dugme bg-turuncu-zemin px-3 py-2 text-sm text-turuncu">
      <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
      <span>{children}</span>
    </p>
  );
}

function YilAraligi({ b }: { b: YilBandi }) {
  return (
    <section aria-label={`${b.yil} fiyat aralığı`} className="flex flex-col gap-3">
      {b.az_veri && <AzVeriUyarisi>Az veri: {b.yil} yılında yalnız {b.adet} ilan var; aralık yanıltıcı olabilir.</AzVeriUyarisi>}
      <div className="grid grid-cols-3 gap-2 sm:gap-3">
        {([["En düşük", b.en_dusuk], ["Ortanca", b.ortanca], ["En yüksek", b.en_yuksek]] as const).map(([ad, deger]) => (
          <div key={ad} className="rounded-kart border border-cizgi bg-kart p-3 sm:p-4">
            <p className="text-xs text-soluk sm:text-sm">{ad}</p>
            <p className="rakam mt-1 font-baslik text-base font-bold whitespace-nowrap sm:text-2xl">{tl(deger)}</p>
          </div>
        ))}
      </div>
      {b.dusuk_ust != null && b.yuksek_alt != null && (
        <p className="text-sm text-soluk">
          <span className="text-dusus">Düşük</span>: {tl(b.dusuk_ust)} ve altı · Orta: {tl(b.dusuk_ust)} – {tl(b.yuksek_alt)} ·{" "}
          <span className="text-kirmizi">Yüksek</span>: {tl(b.yuksek_alt)} ve üstü
        </p>
      )}
    </section>
  );
}

function FiyatAraligi({ ozet, yil, sec }: { ozet: ModelOzetVerisi; yil: number | null; sec: (y: number | null) => void }) {
  const b = yil != null ? ozet.yillar.find((y) => y.yil === yil) : undefined;
  const azlar = ozet.yillar.filter((y) => y.az_veri);
  return (
    <Bolum baslik="Yıla göre fiyat aralığı"
           aciklama={b ? "Bu yılın ilanları ucuzdan pahalıya; bir noktaya dokununca ilan açılır." :
             "Her yıl için en düşük–en yüksek ilan fiyatı ve ortanca (nokta). Bir yıl seçin."}>
      <ChipGrubu etiket="Yıl" className="mb-3">
        <Chip aktif={!b} onClick={() => sec(null)}>Tüm yıllar</Chip>
        {ozet.yillar.map((y) => <Chip key={y.yil} aktif={b?.yil === y.yil} onClick={() => sec(y.yil)}>{y.yil}</Chip>)}
      </ChipGrubu>
      {ozet.yillar.length === 0 ? <p className="text-soluk">Yılı bilinen yayında ilan yok.</p> : (
        <div className="flex flex-col gap-3">
          {b && <YilAraligi b={b} />}
          <YilFiyatGrafigi ozet={ozet} yil={b?.yil ?? null} />
          {!b && azlar.length > 0 && (
            <AzVeriUyarisi>
              Az veri: {azlar.map((y) => `${y.yil} (${y.adet} ilan)`).join(", ")} — bu yılların aralığı yanıltıcı olabilir.
            </AzVeriUyarisi>
          )}
        </div>
      )}
    </Bolum>
  );
}

export function ModelOzeti({ marka, model }: { marka: string; model: string }) {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const yilParam = Number(params.get("yil"));
  const yil = params.get("yil") && Number.isInteger(yilParam) ? yilParam : null;
  const modeller = useMarkaModelleri(marka);
  const ozet = useModelOzeti(marka, model);
  const satir = modeller.data?.find((m) => m.model_anahtar === model);
  const sec = (y: number | null) => router.replace(y == null ? pathname : `${pathname}?yil=${y}`, { scroll: false });
  const ilanSorgusu = new URLSearchParams({ marka_anahtar: marka, model_anahtar: model, ...(yil != null ? { yil: String(yil) } : {}) });
  const p = ozet.data;

  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-1">
        <GeriBaglantisi href={`/piyasa/${encodeURIComponent(marka)}`}>{satir?.marka ?? marka}</GeriBaglantisi>
        <h1 className="font-baslik text-3xl font-bold tracking-tight">{satir ? `${satir.marka} ${satir.model}` : model}</h1>
      </header>
      {ozet.isError ? <HataKutusu hata={ozet.error} /> : !p ? <Skeleton className="h-64 rounded-kart" /> :
       p.aktif_adet === 0 && p.kalkan_adet === 0 ? (
        <EmptyState baslik="Bu modelde ilan yok" aciklama="Adres eski olabilir; markaya dönüp yeniden seçin." />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Kutucuk ad="Yayındaki ilan" deger={sayi(p.aktif_adet)} />
            <Kutucuk ad="Medyan ilan fiyatı" deger={tl(p.medyan_fiyat)} />
            <Kutucuk ad="Muhtemelen kalkan" deger={sayi(p.kalkan_adet)} />
            <Kutucuk ad="Ort. yayında kalma" deger={p.ortalama_yayin_gun != null ? `${p.ortalama_yayin_gun} gün` : "—"} />
          </div>
          <FiyatAraligi ozet={p} yil={yil} sec={sec} />
          <EgilimBolumu p={p} />
          <HaftalikGrafik p={p} />
          <Bolum baslik="Fırsat sıralaması"
                 aciklama="Her ilan kendi hasar sınıfındaki (hasarsız / boyalı / değişenli) benzerleriyle, yıl ve km farkı düzeltilerek karşılaştırılır. En iyi fırsat en üstte; ağır hasarlılar listede yok.">
            <FirsatListesi marka={marka} model={model} />
          </Bolum>
          <Link href={`/ilanlar?${ilanSorgusu}`} className={cn(dugmeSinifi("ikincil"), "self-center")}>
            Tüm ilanları gör{yil != null ? ` (${yil})` : ""}
          </Link>
          <p className="text-sm text-soluk">
            Fiyatlar ilan fiyatıdır, satış fiyatı değildir. &quot;Muhtemelen kalkan&quot; ve yayında kalma süresi tahmindir: 14 gündür görülmeyen
            ilan kalkmış sayılır.
          </p>
        </>
      )}
    </div>
  );
}
