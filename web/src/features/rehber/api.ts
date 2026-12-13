import { api } from "@/shared/api/istemci";
import type { FirsatListesi, MarkaSatiri, ModelOzetVerisi, ModelSatiri } from "./types";
import { FIRSAT_SAYFA } from "./types";

export const markalariGetir = () => api<MarkaSatiri[]>("/api/piyasa/markalar");
export const modelleriGetir = (marka: string) =>
  api<ModelSatiri[]>(`/api/piyasa/modeller?${new URLSearchParams({ marka_anahtar: marka })}`);
export const modelOzetiGetir = (marka: string, model: string) =>
  api<ModelOzetVerisi>(`/api/piyasa?${new URLSearchParams({ marka_anahtar: marka, model_anahtar: model })}`);
export const firsatlariGetir = (marka: string, model: string, sayfa: number) =>
  api<FirsatListesi>(`/api/piyasa/firsatlar?${new URLSearchParams({
    marka_anahtar: marka, model_anahtar: model, sayfa: String(sayfa), adet: String(FIRSAT_SAYFA) })}`);
