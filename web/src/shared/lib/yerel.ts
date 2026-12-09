"use client";

import { useCallback, useSyncExternalStore } from "react";

const dinleyiciler = new Set<() => void>();
const abone = (f: () => void) => {
  dinleyiciler.add(f);
  window.addEventListener("storage", f);
  return () => { dinleyiciler.delete(f); window.removeEventListener("storage", f); };
};

/** localStorage'da tutulan küçük bir tercih (sunucuda varsayılan). */
export function useYerelDeger<T extends string>(anahtar: string, varsayilan: T): [T, (d: T) => void] {
  const deger = useSyncExternalStore(abone, () => (localStorage.getItem(anahtar) as T | null) ?? varsayilan,
                                     () => varsayilan);
  const yaz = useCallback((d: T) => {
    localStorage.setItem(anahtar, d);
    dinleyiciler.forEach((f) => f());
  }, [anahtar]);
  return [deger, yaz];
}
