import { api } from "@/shared/api/istemci";
import type { ModelSatiri, PiyasaOzeti } from "./types";

export const modelleriGetir = () => api<ModelSatiri[]>("/api/piyasa/modeller");
export function piyasaGetir(anahtar: string) {
  const [marka_anahtar, model_anahtar] = anahtar.split("/");
  return api<PiyasaOzeti>(`/api/piyasa?${new URLSearchParams({ marka_anahtar, model_anahtar })}`);
}
