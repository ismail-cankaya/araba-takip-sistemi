"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { degisimMetni, degisimRengi, useMarkaOzetleri, type MarkaOzetSatiri } from "@/features/piyasa";
import { sayi, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { HataKutusu, Skeleton } from "@/shared/ui";

const markaYolu = (m: MarkaOzetSatiri) => `/ilanlar?${new URLSearchParams({ marka: m.marka_anahtar })}`;

function Degisim({ n }: { n: number | null }) {
  return <span className={cn("rakam", degisimRengi(n))}>{degisimMetni(n)}</span>;
}

function Kutu({ ad, deger, alt, href }: { ad: string; deger: string; alt?: React.ReactNode; href?: string }) {
  const ic = (
    <>
      <span className="text-sm text-soluk">{ad}</span>
      <span className="rakam font-baslik text-2xl font-bold">{deger}</span>
      {alt && <span className="text-sm">{alt}</span>}
    </>
  );
  const sinif = "flex min-w-0 flex-col rounded-kart border border-cizgi bg-kart px-4 py-3 shadow-kart";
  return href ? <Link href={href} className={cn(sinif, "hover:border-soluk")}>{ic}</Link> : <div className={sinif}>{ic}</div>;
}

/** Genel piyasa ve marka marka tablo. Ortalama fiyat yayındaki ilanların medyanıdır; değişim model bazında. */
export function PiyasaGenel({ yeniSayisi, dusenSayisi }: { yeniSayisi: number; dusenSayisi: number }) {
  const router = useRouter();
  const sorgu = useMarkaOzetleri();
  if (sorgu.isError) return <HataKutusu hata={sorgu.error} />;
  if (sorgu.isPending) return <Skeleton className="h-64 rounded-kart" />;
  const { toplam: t, markalar } = sorgu.data;
  return (
    <>
      <section aria-labelledby="piyasa-baslik" className="flex flex-col gap-3">
        <h2 id="piyasa-baslik" className="font-baslik text-xl font-bold">Genel piyasa</h2>
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Kutu ad="Ortalama fiyat" deger={tl(t.medyan_fiyat)}
                alt={t.degisim_7 == null ? <span className="text-soluk">Haftalık değişim için veri az</span>
                  : <><Degisim n={t.degisim_7} /> <span className="text-soluk">bu hafta</span></>} />
          <Kutu ad="İlan sayısı" deger={sayi(t.adet)} alt={<span className="text-soluk">{sayi(t.aktif_adet)} yayında</span>}
                href="/ilanlar" />
          <Kutu ad="Yeni ilanlar" deger={sayi(yeniSayisi)} alt={<span className="text-soluk">son 48 saatte</span>}
                href="/ilanlar?durum=yeni" />
          <Kutu ad="Fiyatı düşen" deger={sayi(dusenSayisi)} alt={<span className="text-soluk">ilk fiyatının altında</span>}
                href="/ilanlar?durum=dusen" />
        </div>
      </section>
      <section aria-labelledby="markalar-baslik" className="flex flex-col gap-3">
        <h2 id="markalar-baslik" className="font-baslik text-xl font-bold">Markalar</h2>
        {/* geniş ekranda tablo */}
        <div className="hidden overflow-hidden rounded-kart border border-cizgi bg-kart shadow-kart sm:block">
          <table className="w-full text-left">
            <thead className="border-b border-cizgi text-sm text-soluk">
              <tr>
                <th scope="col" className="px-4 py-2 font-medium">Marka</th>
                <th scope="col" className="px-4 py-2 text-right font-medium">Ortalama fiyat</th>
                <th scope="col" className="px-4 py-2 text-right font-medium">7 gün</th>
                <th scope="col" className="px-4 py-2 text-right font-medium">30 gün</th>
                <th scope="col" className="px-4 py-2 text-right font-medium">İlan</th>
                <th scope="col" className="px-4 py-2 text-right font-medium">Fırsat</th>
              </tr>
            </thead>
            <tbody>
              {markalar.map((m) => (
                <tr key={m.marka_anahtar} onClick={() => router.push(markaYolu(m))}
                    className="cursor-pointer border-b border-cizgi last:border-0 hover:bg-zemin">
                  <th scope="row" className="px-4 py-2 font-semibold">
                    <Link href={markaYolu(m)} className="hover:underline" onClick={(e) => e.stopPropagation()}>
                      {m.marka ?? m.marka_anahtar}
                    </Link>
                  </th>
                  <td className="rakam px-4 py-2 text-right">{tl(m.medyan_fiyat)}</td>
                  <td className="px-4 py-2 text-right"><Degisim n={m.degisim_7} /></td>
                  <td className="px-4 py-2 text-right"><Degisim n={m.degisim_30} /></td>
                  <td className="rakam px-4 py-2 text-right">{sayi(m.adet)}</td>
                  <td className={cn("rakam px-4 py-2 text-right", m.firsat > 0 && "font-semibold text-dusus")}>{sayi(m.firsat)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {/* telefonda kartlar */}
        <ul className="flex flex-col gap-2 sm:hidden">
          {markalar.map((m) => (
            <li key={m.marka_anahtar}>
              <Link href={markaYolu(m)} className="flex items-center justify-between gap-3 rounded-kart border border-cizgi bg-kart px-4 py-3">
                <span className="min-w-0">
                  <span className="block font-semibold">{m.marka ?? m.marka_anahtar}</span>
                  <span className="rakam block text-sm text-soluk">{sayi(m.adet)} ilan · {sayi(m.firsat)} fırsat</span>
                </span>
                <span className="text-right">
                  <span className="rakam block font-semibold">{tl(m.medyan_fiyat)}</span>
                  <span className="block text-sm">7g <Degisim n={m.degisim_7} /> · 30g <Degisim n={m.degisim_30} /></span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
