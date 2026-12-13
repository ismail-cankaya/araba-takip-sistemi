import Link from "next/link";
import type { BadgeTon } from "@/shared/ui";
import { Badge, EmptyState, Foto } from "@/shared/ui";
import { km, sayi, tl } from "@/shared/lib/bicim";
import type { PanelFirsati, Rozet } from "../types";

const TON: Record<Rozet["ton"], BadgeTon> = { iyi: "dusus", dikkat: "dikkat", kotu: "kotu", notr: "notr" };

/** "piyasanın %12 altında" */
export function ucuzlukMetni(sapma: number | null): string | null {
  if (sapma == null || sapma >= 0) return null;
  return `piyasanın %${Math.abs(sapma).toLocaleString("tr-TR", { maximumFractionDigits: 0 })} altında`;
}

function FirsatKarti({ f }: { f: PanelFirsati }) {
  const baslik = f.model_adi ?? [f.marka, f.model, f.seri].filter(Boolean).join(" ");
  return (
    <li className="w-60 shrink-0 snap-start sm:w-64">
      <Link href={`/ilanlar/${f.id}`}
            className="flex h-full flex-col gap-2 rounded-kart border border-cizgi bg-kart p-3 shadow-kart hover:border-soluk">
        <Foto src={f.resim_url} className="aspect-[4/3] w-full" />
        <div className="min-w-0">
          <p className="truncate font-semibold">{baslik}</p>
          <p className="rakam truncate text-sm text-soluk">{[f.yil, km(f.km), f.il].filter(Boolean).join(" · ")}</p>
        </div>
        <div className="flex flex-wrap items-baseline justify-between gap-x-2">
          <span className="rakam font-baslik text-xl font-bold">{tl(f.son_fiyat)}</span>
          <span className="rakam text-sm font-semibold text-dusus">{ucuzlukMetni(f.sapma_yuzde)}</span>
        </div>
        {f.rozetler.length > 0 && (
          <ul className="mt-auto flex flex-wrap gap-1" aria-label="Risk bilgileri">
            {f.rozetler.map((r) => (
              <li key={r.tur} title={r.aciklama ?? undefined}><Badge ton={TON[r.ton]}>{r.metin}</Badge></li>
            ))}
          </ul>
        )}
      </Link>
    </li>
  );
}

export function FirsatKartlari({ firsatlar, toplam }: { firsatlar: PanelFirsati[]; toplam: number }) {
  return (
    <section aria-labelledby="firsatlar-baslik" className="flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="firsatlar-baslik" className="font-baslik text-xl font-bold">En iyi fırsatlar</h2>
        <Link href="/ilanlar?durum=firsat" className="text-sm font-medium text-plaka hover:underline">
          Tüm fırsatlar ({sayi(toplam)})
        </Link>
      </div>
      {firsatlar.length === 0 ? (
        <EmptyState baslik="Detayı tam fırsat yok"
                    aciklama="Piyasanın altındaki ilanların detayı ve hasar bilgisi tarandıkça burada görünür." />
      ) : (
        <ul className="-mx-4 flex snap-x gap-3 overflow-x-auto px-4 pb-2 sm:-mx-6 sm:px-6 lg:mx-0 lg:px-0">
          {firsatlar.map((f) => <FirsatKarti key={f.id} f={f} />)}
        </ul>
      )}
    </section>
  );
}
