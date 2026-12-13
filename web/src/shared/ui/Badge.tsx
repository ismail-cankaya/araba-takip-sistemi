import type { ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

export type BadgeTon = "yeni" | "dusus" | "dikkat" | "kotu" | "notr";

const TON: Record<BadgeTon, string> = {
  yeni: "bg-sinyal text-sinyal-yazi",
  dusus: "bg-dusus-zemin text-dusus",
  dikkat: "bg-turuncu-zemin text-turuncu",
  kotu: "bg-kirmizi/15 text-kirmizi",
  notr: "bg-zemin text-soluk",
};

export function Badge({ ton = "notr", className, children }: { ton?: BadgeTon; className?: string; children: ReactNode }) {
  return (
    <span className={cn("inline-flex h-6 items-center gap-1 rounded-md px-2 text-xs font-semibold whitespace-nowrap",
                        TON[ton], className)}>
      {children}
    </span>
  );
}
