import { gonder } from "@/shared/api/istemci";
import type { SaticiGirdi, SaticiSonucu } from "./types";

export const saticiHesapla = (g: SaticiGirdi) => gonder<SaticiSonucu>("/api/satici", "POST", g);
