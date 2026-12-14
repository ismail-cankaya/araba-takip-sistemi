import Link from "next/link";
import { DURUM_ADLARI, MOD_ADLARI, SITE_ADLARI, type TaramaIsi } from "@/features/taramalar";
import { goreceZaman, sayi } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";

const DURUM_RENGI: Record<string, string> = { bitti: "text-dusus", hata: "text-kirmizi", iptal: "text-soluk", atlandi: "text-soluk" };

/** Son taramalar ve detayı eksik ilanlar. */
export function TaramaOzeti({ taramalar, eksik }: { taramalar: TaramaIsi[]; eksik: number }) {
  return (
    <section aria-labelledby="son-taramalar-baslik" className="grid gap-3 lg:grid-cols-[2fr_1fr]">
      <div className="flex min-w-0 flex-col gap-3">
        <div className="flex items-baseline justify-between gap-3">
          <h2 id="son-taramalar-baslik" className="font-baslik text-xl font-bold">Son taramalar</h2>
          <Link href="/taramalar" className="text-sm font-medium text-plaka hover:underline">Tümü</Link>
        </div>
        {taramalar.length === 0 ? <p className="text-soluk">Henüz tarama yapılmadı.</p> : (
          <ul className="divide-y divide-cizgi rounded-kart border border-cizgi bg-kart">
            {taramalar.map((t) => (
              <li key={t.id} className="flex flex-wrap items-baseline justify-between gap-x-3 px-4 py-2.5">
                <span className="min-w-0">
                  <span className="font-medium">{t.arama_adi ?? "Genel"}</span>{" "}
                  <span className="text-sm text-soluk">{SITE_ADLARI[t.site] ?? t.site} · {(MOD_ADLARI[t.mod] ?? t.mod).toLowerCase()}</span>
                </span>
                <span className="rakam text-sm">
                  <span className={cn(DURUM_RENGI[t.durum])}>{DURUM_ADLARI[t.durum] ?? t.durum}</span>
                  <span className="text-soluk"> · {sayi(t.ilan_okunan)} ilan, {sayi(t.yeni)} yeni · </span>
                  <span className="text-soluk" suppressHydrationWarning>{goreceZaman(t.bitis ?? t.planlanan)}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="flex flex-col justify-between gap-2 rounded-kart border border-cizgi bg-kart p-4 shadow-kart">
        <p className="text-sm text-soluk">Detayı eksik ilan</p>
        <p className="rakam font-baslik text-3xl font-bold">{sayi(eksik)}</p>
        <p className="text-sm text-soluk">Açıklama ve hasar bilgisi olmadan fırsatlar listesine girmez.</p>
        {eksik > 0 && <Link href="/taramalar" className="font-medium text-plaka hover:underline">Eksik detayları tara</Link>}
      </div>
    </section>
  );
}
