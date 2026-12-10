"use client";

import { CarFront } from "lucide-react";
import { useState } from "react";
import { cn } from "@/shared/lib/cn";

/** İlan fotoğrafı; yoksa ya da yüklenemezse sade bir yer tutucu. */
export function Foto({ src, alt = "", className }: { src: string | null | undefined; alt?: string; className?: string }) {
  const [hata, setHata] = useState(false);
  const kutu = cn("overflow-hidden rounded-foto bg-ray", className);
  if (!src || hata) {
    return (
      <div className={cn(kutu, "grid place-items-center text-soluk")} role={alt ? "img" : undefined} aria-label={alt || undefined}>
        <CarFront className="size-8 opacity-50" aria-hidden />
      </div>
    );
  }
  return (
    <div className={kutu}>
      {/* eslint-disable-next-line @next/next/no-img-element -- dış CDN, Next görüntü sunucusu kullanılmıyor */}
      <img src={src} alt={alt} loading="lazy" referrerPolicy="no-referrer" onError={() => setHata(true)}
           className="size-full object-cover" />
    </div>
  );
}
