/** Yüzde değişim metni ve yönü: "+2,3%", "−1,5%"; veri yoksa "—". */
export function degisimMetni(n: number | null | undefined): string {
  if (n == null) return "—";
  if (n === 0) return "%0";
  const s = Math.abs(n).toLocaleString("tr-TR", { maximumFractionDigits: 1 });
  return `${n > 0 ? "+" : "−"}%${s}`;
}

/** Fiyat düşüşü alıcı için iyi: düşüş yeşil, artış turuncu. */
export function degisimRengi(n: number | null | undefined): string {
  if (n == null || Math.abs(n) < 0.5) return "text-soluk";
  return n < 0 ? "text-dusus" : "text-turuncu";
}
