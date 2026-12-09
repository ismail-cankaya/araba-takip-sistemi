"use client";

import { useEffect, useState } from "react";

/** Değer `ms` boyunca değişmeden kalınca güncellenen kopya. */
export function useGecikmeliDeger<T>(deger: T, ms = 300): T {
  const [gecikmeli, setGecikmeli] = useState(deger);
  useEffect(() => {
    const t = setTimeout(() => setGecikmeli(deger), ms);
    return () => clearTimeout(t);
  }, [deger, ms]);
  return gecikmeli;
}
