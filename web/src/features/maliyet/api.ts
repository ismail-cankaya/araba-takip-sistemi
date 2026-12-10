import { api, gonder } from "@/shared/api/istemci";
import type { MaliyetAyarlari } from "./types";

export const maliyetAyarlariGetir = () => api<MaliyetAyarlari>("/api/maliyet/ayarlar");
export const maliyetAyarlariYaz = (g: Record<string, unknown>) => gonder<MaliyetAyarlari>("/api/maliyet/ayarlar", "PUT", g);
