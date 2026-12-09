import type { KeyboardEvent } from "react";
import { cn } from "@/shared/lib/cn";

type Sekme = { anahtar: string; ad: string };
type Props = { sekmeler: Sekme[]; secili: string; onSec: (anahtar: string) => void; className?: string; etiket?: string };

export function Tabs({ sekmeler, secili, onSec, className, etiket }: Props) {
  function tus(e: KeyboardEvent, i: number) {
    const n = sekmeler.length;
    const hedef = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
    if (hedef === undefined) return;
    e.preventDefault();
    onSec(sekmeler[hedef].anahtar);
    (e.currentTarget.parentElement?.children[hedef] as HTMLElement | undefined)?.focus();
  }
  return (
    <div role="tablist" aria-label={etiket}
         className={cn("flex gap-1 overflow-x-auto border-b border-cizgi [scrollbar-width:none]", className)}>
      {sekmeler.map((s, i) => {
        const aktif = s.anahtar === secili;
        return (
          <button key={s.anahtar} type="button" role="tab" aria-selected={aktif} tabIndex={aktif ? 0 : -1}
                  id={`sekme-${s.anahtar}`} onClick={() => onSec(s.anahtar)} onKeyDown={(e) => tus(e, i)}
                  className={cn("relative h-11 shrink-0 px-3 text-[15px] whitespace-nowrap",
                                aktif ? "font-semibold text-yazi" : "text-soluk hover:text-yazi")}>
            {s.ad}
            {aktif && <span aria-hidden className="absolute inset-x-2 -bottom-px h-[3px] rounded-full bg-sinyal" />}
          </button>
        );
      })}
    </div>
  );
}
