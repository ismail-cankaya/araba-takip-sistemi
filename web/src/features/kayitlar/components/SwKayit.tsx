"use client";

import { useEffect } from "react";

/** Bildirimler ve ana ekrana ekleme için service worker kaydı. */
export function SwKayit() {
  useEffect(() => {
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
  }, []);
  return null;
}
