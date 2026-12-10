"use client";

import { X } from "lucide-react";
import { useEffect, useId, useRef, type ReactNode } from "react";
import { IconButton } from "./IconButton";

type Props = { acik: boolean; onKapat: () => void; baslik: string; children: ReactNode };

const ODAKLANABILIR = 'a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])';

/** Alttan açılan sayfa. Esc ve arka plan tıklaması kapatır, odak içeride kalır. */
export function Sheet({ acik, onKapat, baslik, children }: Props) {
  const panel = useRef<HTMLDivElement>(null);
  const baslikId = useId();
  const kapatRef = useRef(onKapat);
  useEffect(() => { kapatRef.current = onKapat; });

  useEffect(() => {
    if (!acik) return;
    const onceki = document.activeElement as HTMLElement | null;
    panel.current?.focus();
    const tus = (e: KeyboardEvent) => {
      if (e.key === "Escape") kapatRef.current();
      if (e.key !== "Tab" || !panel.current) return;
      const ogeler = [...panel.current.querySelectorAll<HTMLElement>(ODAKLANABILIR)];
      if (ogeler.length === 0) return;
      const ilk = ogeler[0], son = ogeler[ogeler.length - 1];
      if (e.shiftKey && document.activeElement === ilk) { e.preventDefault(); son.focus(); }
      else if (!e.shiftKey && document.activeElement === son) { e.preventDefault(); ilk.focus(); }
    };
    document.addEventListener("keydown", tus);
    const tasma = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", tus);
      document.body.style.overflow = tasma;
      onceki?.focus?.();
    };
  }, [acik]);

  if (!acik) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center">
      <div data-testid="sheet-arka" className="sheet-arka absolute inset-0 bg-black/45" onClick={onKapat} />
      <div ref={panel} role="dialog" aria-modal="true" aria-labelledby={baslikId} tabIndex={-1}
           className="sheet-panel relative flex max-h-[88dvh] w-full max-w-xl flex-col rounded-t-kart bg-kart
                      pb-[env(safe-area-inset-bottom)] shadow-xl outline-none">
        <div className="flex items-center justify-between gap-2 border-b border-cizgi py-1 pr-2 pl-5">
          <h2 id={baslikId} className="font-baslik text-lg font-semibold">{baslik}</h2>
          <IconButton etiket="Kapat" onClick={onKapat}><X /></IconButton>
        </div>
        <div className="overflow-y-auto overscroll-contain p-4">{children}</div>
      </div>
    </div>
  );
}
