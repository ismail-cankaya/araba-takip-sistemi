import { api, gonder } from "@/shared/api/istemci";
import type { Yakalama } from "./types";

export const kayitlariGetir = (adet = 100) => api<Yakalama[]>(`/api/yakalamalar?adet=${adet}`);
export const pushAnahtari = () => api<{ acik_anahtar: string }>("/api/push/anahtar");
export const aboneOl = (abonelik: PushSubscriptionJSON) => gonder<void>("/api/push/abonelik", "POST", abonelik);
export const aboneliktenCik = (endpoint: string) => gonder<void>("/api/push/abonelik", "DELETE", { endpoint });
export const denemeGonder = () => gonder<{ gonderilen: number }>("/api/push/deneme", "POST");
