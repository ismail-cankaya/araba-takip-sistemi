import type { ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

type Props = { aktif: boolean; sayi?: number | null; onClick: () => void; children: ReactNode };

export function Chip({ aktif, sayi, onClick, children }: Props) {
  return (
    <button type="button" aria-pressed={aktif} onClick={onClick}
            className={cn("inline-flex h-11 shrink-0 items-center gap-1.5 rounded-full border px-4 text-sm font-medium",
                          "transition-colors whitespace-nowrap",
                          aktif ? "border-yazi bg-yazi text-kart" : "border-cizgi bg-kart text-yazi hover:border-soluk")}>
      {children}
      {sayi != null && (
        <span className={cn("rakam text-xs", aktif ? "opacity-80" : "text-soluk")}>{sayi}</span>
      )}
    </button>
  );
}

/** Yatay kaydırılabilir çip sırası; sayfa kaymaz, yalnız sıra kayar. */
export function ChipGrubu({ children, className, etiket }: { children: ReactNode; className?: string; etiket?: string }) {
  return (
    <div role="group" aria-label={etiket}
         className={cn("-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 [scrollbar-width:none] lg:mx-0 lg:px-0", className)}>
      {children}
    </div>
  );
}
