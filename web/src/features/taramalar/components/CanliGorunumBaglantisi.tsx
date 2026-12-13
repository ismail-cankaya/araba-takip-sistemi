"use client";

import { useSyncExternalStore } from "react";
import { canliGorunumAdresi } from "../types";

const bosAbone = () => () => {};

/** Sunucuda 127.0.0.1 ile çizilir, tarayıcıda sayfanın açıldığı makine adına geçer (telefonda bilgisayarın IP'si). */
export function CanliGorunumBaglantisi({ className, children }: { className?: string; children: React.ReactNode }) {
  const makine = useSyncExternalStore(bosAbone, () => window.location.hostname, () => "127.0.0.1");
  return (
    <a href={canliGorunumAdresi(makine)} target="_blank" rel="noreferrer" className={className}>
      {children}
    </a>
  );
}
