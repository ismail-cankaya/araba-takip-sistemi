import type { IlanOzet } from "@/features/ilanlar";
import type { TaramaIsi } from "@/features/taramalar";

export type SonrakiTarama = { arama_adi: string; zaman: string; mod: string };

export type Rozet = { tur: string; metin: string; ton: "iyi" | "dikkat" | "kotu" | "notr"; aciklama: string | null };
/** Detayı ve hasar durumu bilinen, piyasaya göre ucuz ilan. */
export type PanelFirsati = IlanOzet & { rozetler: Rozet[] };

export type PanelVerisi = {
  yeni_sayisi: number;
  dusen_sayisi: number;
  firsat_sayisi: number;
  firsatlar: PanelFirsati[];
  eksik_detay_sayisi: number;
  son_taramalar: TaramaIsi[];
  aktif_tarama: TaramaIsi | null;
  sonraki_tarama: SonrakiTarama | null;
};
