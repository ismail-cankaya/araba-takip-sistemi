// Piyasa göstergesi hesapları: ray −%20…+%20, orta çizgi adil değer.

export type PiyasaSinifi = "ucuz" | "pahali" | "notr";

/** Noktanın raydaki yüzde konumu: 50 + sapma × 2,5, %2–%98 arasında. */
export function piyasaKonumu(sapma: number): number {
  return Math.min(98, Math.max(2, 50 + sapma * 2.5));
}

export function piyasaSinifi(sapma: number): PiyasaSinifi {
  if (sapma <= -5) return "ucuz";
  if (sapma >= 5) return "pahali";
  return "notr";
}

export function piyasaMetni(sapma: number): string {
  const yuzde = Math.round(Math.abs(sapma));
  if (Math.abs(sapma) < 1 || yuzde === 0) return "Piyasa değerinde";
  return sapma < 0 ? `Piyasanın %${yuzde} altında` : `Piyasanın %${yuzde} üstünde`;
}
