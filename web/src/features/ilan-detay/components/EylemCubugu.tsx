import { ExternalLink } from "lucide-react";
import { IlgilenmiyorumMenusu, NEDENLER, TakipDugmesi } from "@/features/ilanlar";
import { cn } from "@/shared/lib/cn";
import { dugmeSinifi } from "@/shared/ui";
import type { IlanDetay } from "../types";

function SitedeAc({ url, className }: { url: string; className?: string }) {
  return (
    <a href={url} target="_blank" rel="noreferrer" className={cn(dugmeSinifi("birincil"), className)}>
      Sitede aç<ExternalLink className="size-4" aria-hidden />
    </a>
  );
}

/** Bilgisayarda sağ karttaki eylemler. */
export function Eylemler({ ilan }: { ilan: IlanDetay }) {
  const neden = NEDENLER.find(([k]) => k === ilan.ilgilenmeme_nedeni)?.[1];
  return (
    <div className="flex flex-col gap-2">
      <SitedeAc url={ilan.url} className="w-full" />
      <div className="grid grid-cols-2 gap-2 [&>*]:w-full">
        <TakipDugmesi id={ilan.id} takip={ilan.takip} metinli />
        <IlgilenmiyorumMenusu ilan={ilan} metinli />
      </div>
      {ilan.ilgilenmiyorum && <p className="text-sm text-soluk">İlgilenmiyorum{neden ? ` · ${neden}` : ""}</p>}
      {ilan.satildi && <p className="text-sm text-soluk">Satıldı olarak işaretli (satıcı modunda kullanılır).</p>}
    </div>
  );
}

/** Telefonda alt menünün üstünde sabit eylem çubuğu. */
export function EylemCubugu({ ilan }: { ilan: IlanDetay }) {
  return (
    <div className="fixed inset-x-0 bottom-[calc(57px+env(safe-area-inset-bottom))] z-30 border-t border-cizgi bg-kart/95
                    px-4 py-2 backdrop-blur lg:hidden">
      <div className="mx-auto flex max-w-xl items-center gap-2">
        <IlgilenmiyorumMenusu ilan={ilan} />
        <TakipDugmesi id={ilan.id} takip={ilan.takip} metinli />
        <SitedeAc url={ilan.url} className="flex-1" />
      </div>
    </div>
  );
}
