import { api, gonder } from "@/shared/api/istemci";
import type { IlanDetay, MaliyetOzeti, PazarlikOnerisi, RaporSonucu, RaporTuru, SoruListesi } from "./types";

const yol = (id: number, ek = "") => `/api/ilanlar/${id}${ek}`;

export const detayGetir = (id: number) => api<IlanDetay>(yol(id));
export const notKaydet = (id: number, notu: string) => gonder<IlanDetay>(yol(id), "PATCH", { notu });
export const sorularGetir = (id: number) => api<SoruListesi>(yol(id, "/sorular"));
export const aiSorulari = (id: number) => gonder<SoruListesi>(yol(id, "/sorular/ai"), "POST");
export const maliyetGetir = (id: number, yillikKm: number | null) =>
  api<MaliyetOzeti>(yol(id, `/maliyet${yillikKm ? `?yillik_km=${yillikKm}` : ""}`));
export const pazarlikGetir = (id: number) => api<PazarlikOnerisi>(yol(id, "/pazarlik"));
export const raporlarGetir = (id: number) => api<RaporSonucu[]>(yol(id, "/raporlar"));
export const raporGonder = (id: number, tur: RaporTuru, metin: string) =>
  gonder<RaporSonucu>(yol(id, "/raporlar"), "POST", { tur, metin });
export const ayniAracBirlestir = (id: number, digerId: number) =>
  gonder<IlanDetay>(yol(id, "/ayni-arac"), "POST", { diger_id: digerId });
export const aractanAyir = (id: number) => gonder<IlanDetay>(yol(id, "/arac"), "DELETE");
export const fotografAnalizi = (id: number) => gonder<{ durum: string }>(yol(id, "/fotograflar/analiz"), "POST");
export const aciklamaGonder = (kaynak: string, sayfa_url: string, metin: string) =>
  gonder<unknown>("/api/aciklamalar", "POST", { kaynak, sayfa_url, metin });
