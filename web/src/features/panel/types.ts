import type { IlanOzet } from "@/features/ilanlar";
import type { TaramaIsi } from "@/features/taramalar";

export type SonrakiTarama = { arama_adi: string; zaman: string; mod: string };

export type PanelVerisi = {
  yeni_sayisi: number;
  dusen_sayisi: number;
  firsat_sayisi: number;
  dusenler: IlanOzet[];
  yeniler: IlanOzet[];
  aktif_tarama: TaramaIsi | null;
  sonraki_tarama: SonrakiTarama | null;
};
