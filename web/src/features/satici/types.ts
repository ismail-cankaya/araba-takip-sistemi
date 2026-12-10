export type SaticiGirdi = { marka_anahtar: string; model_anahtar: string; yil: number; km: number; vites: string; fiyat: number | null };
export type SaticiSonucu =
  | { yeterli: false; orneklem: number; gereken: number }
  | {
      yeterli: true; orneklem: number; adil_deger: number; alt: number; ust: number; fiyat: number | null;
      sapma_yuzde: number; tahmini_gun: number | null; gun_orneklem: number; benzer_aktif: number; daha_ucuz_benzer: number;
    };
