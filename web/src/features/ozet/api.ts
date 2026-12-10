import { api, gonder } from "@/shared/api/istemci";
import type { GunlukOzet } from "./types";

export const ozetleriGetir = () => api<GunlukOzet[]>("/api/ozetler");
export const ozetOlustur = (gonderilsin: boolean) => gonder<GunlukOzet>("/api/ozetler", "POST", { gonder: gonderilsin });
