import { api } from "@/shared/api/istemci";
import type { FirsatListesi, MarkaOzetleri, MarkaSatiri, ModelOzetVerisi, ModelSatiri } from "./types";
import { FIRSAT_SAYFA } from "./types";

/** Marka verilmezse tüm modeller (Aracımı satarsam bunu kullanır). */
export const modelleriGetir = (marka?: string) =>
  api<ModelSatiri[]>(marka ? `/api/piyasa/modeller?${new URLSearchParams({ marka_anahtar: marka })}` : "/api/piyasa/modeller");
export const markaOzetleriGetir = () => api<MarkaOzetleri>("/api/piyasa/marka-ozetleri");
export const markalariGetir = () => api<MarkaSatiri[]>("/api/piyasa/markalar");
export const modelOzetiGetir = (marka: string, model: string) =>
  api<ModelOzetVerisi>(`/api/piyasa?${new URLSearchParams({ marka_anahtar: marka, model_anahtar: model })}`);
export const firsatlariGetir = (marka: string, model: string, sayfa: number) =>
  api<FirsatListesi>(`/api/piyasa/firsatlar?${new URLSearchParams({
    marka_anahtar: marka, model_anahtar: model, sayfa: String(sayfa), adet: String(FIRSAT_SAYFA) })}`);
