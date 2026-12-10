import { api, gonder } from "@/shared/api/istemci";
import type { Arama, AramaGirdi, Filtreler, Meta, Onizleme, SerbestSonuc } from "./types";

export const aramalariGetir = () => api<Arama[]>("/api/aramalar");
export const aramaGetir = (id: number) => api<Arama>(`/api/aramalar/${id}`);
export const aramaKaydet = (id: number | null, g: AramaGirdi) =>
  id ? gonder<Arama>(`/api/aramalar/${id}`, "PUT", g) : gonder<Arama>("/api/aramalar", "POST", g);
export const aramaSil = (id: number) => gonder<void>(`/api/aramalar/${id}`, "DELETE");
export const metaGetir = () => api<Meta>("/api/meta");
export const onizlemeGetir = (filtreler: Filtreler) => gonder<Onizleme>("/api/aramalar/onizleme", "POST", { filtreler });
export const serbestCevir = (metin: string) => gonder<SerbestSonuc>("/api/aramalar/serbest", "POST", { metin });
