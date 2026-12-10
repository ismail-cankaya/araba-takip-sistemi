"use client";

import { ChevronLeft } from "lucide-react";
import { useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { Foto } from "@/shared/ui";
import { buyukFoto } from "../bulgular";

type Props = { resim: string | null; ad: string; liste?: string; children?: ReactNode };

/** Telefonda kenardan kenara fotoğraf ve geri düğmesi; bilgisayarda yuvarlak köşeli.
 *  `children` fotoğrafın üstüne bindirilir (önceki/sonraki düğmeleri). */
export function FotoBaslik({ resim, ad, liste = "", children }: Props) {
  const router = useRouter();
  function geri() {
    if (window.history.length > 1) router.back();
    else router.push(liste ? `/ilanlar?${liste}` : "/ilanlar");
  }
  return (
    <div className="relative -mx-4 -mt-4 sm:-mx-6 lg:mx-0 lg:mt-0">
      <Foto src={buyukFoto(resim)} alt={ad} className="aspect-[4/3] w-full rounded-none lg:aspect-[16/10] lg:rounded-kart" />
      <button type="button" onClick={geri} aria-label="İlanlara dön"
              className="absolute top-[max(12px,env(safe-area-inset-top))] left-3 grid size-11 place-items-center rounded-full
                         bg-kart/90 text-yazi shadow-md backdrop-blur lg:hidden">
        <ChevronLeft className="size-6" aria-hidden />
      </button>
      {children}
    </div>
  );
}
