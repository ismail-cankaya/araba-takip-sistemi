import type { ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

type Props = { baslik: string; aciklama?: ReactNode; eylem?: ReactNode; className?: string };

/** Boş ya da hata durumu: ne olduğunu ve ne yapılacağını söyler. */
export function EmptyState({ baslik, aciklama, eylem, className }: Props) {
  return (
    <div className={cn("flex flex-col items-start gap-2 rounded-kart border border-dashed border-cizgi px-5 py-6", className)}>
      <p className="font-baslik text-lg font-semibold">{baslik}</p>
      {aciklama && <div className="max-w-prose text-soluk">{aciklama}</div>}
      {eylem && <div className="mt-2">{eylem}</div>}
    </div>
  );
}

export function HataKutusu({ hata, className }: { hata: unknown; className?: string }) {
  const metin = hata instanceof Error ? hata.message : String(hata);
  return (
    <div role="alert" className={cn("rounded-dugme border border-kirmizi/40 bg-kart px-4 py-3 text-kirmizi", className)}>
      {metin}
    </div>
  );
}
