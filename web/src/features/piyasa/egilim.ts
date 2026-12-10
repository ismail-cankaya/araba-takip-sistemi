const yuzde = (n: number) => `%${Math.abs(n).toLocaleString("tr-TR")}`;

/** Aylık eğilim (backend piyasa.egilim ile aynı eşik: |%| < 1 yatay). */
export function egilimMetni(ayda_yuzde: number | null): string {
  if (ayda_yuzde == null) return "Eğilim için yeterli veri yok";
  if (Math.abs(ayda_yuzde) < 1) return `→ Yatay (ayda ${ayda_yuzde < 0 ? "−" : ""}${yuzde(ayda_yuzde)})`;
  return ayda_yuzde < 0 ? `↘ Ayda ${yuzde(ayda_yuzde)} düşüyor` : `↗ Ayda ${yuzde(ayda_yuzde)} artıyor`;
}
