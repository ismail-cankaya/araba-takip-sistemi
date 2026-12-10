import Link from "next/link";
import { detayYolu, type IlanOzet } from "@/features/ilanlar";
import { tl } from "@/shared/lib/bicim";
import { Foto } from "@/shared/ui";

/** Telefonda yatay kayan, bilgisayarda ızgara küçük ilan kartları. */
export function YeniIlanSeridi({ ilanlar }: { ilanlar: IlanOzet[] }) {
  return (
    <ul className="-mx-4 flex snap-x scroll-px-4 gap-3 overflow-x-auto px-4 pb-1 sm:scroll-px-6 [scrollbar-width:none] sm:-mx-6 sm:px-6
                   lg:mx-0 lg:grid lg:grid-cols-2 lg:overflow-visible lg:px-0">
      {ilanlar.map((i) => (
        <li key={i.id} className="w-44 shrink-0 snap-start lg:w-auto">
          <Link href={detayYolu(i.id, "durum=yeni")} className="flex flex-col gap-2 rounded-kart border border-cizgi bg-kart p-2 shadow-kart hover:border-soluk">
            <Foto src={i.resim_url} className="aspect-[4/3] w-full" />
            <span className="line-clamp-2 min-h-10 px-1 font-baslik text-[15px] leading-tight font-semibold">{i.model_adi ?? "Adsız ilan"}</span>
            <span className="flex items-baseline justify-between gap-2 px-1 pb-1">
              <span className="rakam font-baslik text-lg font-bold">{tl(i.son_fiyat)}</span>
              <span className="text-xs text-soluk">{i.yil ?? ""}</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
