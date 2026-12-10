import { api, gonder } from "@/shared/api/istemci";
import { apiSorgusu, type IlanFiltresi } from "./filtre";
import type { IlanGuncelleme, IlanListesi } from "./types";

export const ilanlariGetir = (f: IlanFiltresi, sayfa: number, adet: number) =>
  api<IlanListesi>(`/api/ilanlar?${apiSorgusu(f, sayfa, adet)}`);

export const ilanGuncelle = <T = unknown>(id: number, g: IlanGuncelleme) => gonder<T>(`/api/ilanlar/${id}`, "PATCH", g);

export const aramaAdlariGetir = () => api<{ id: number; ad: string }[]>("/api/aramalar");
