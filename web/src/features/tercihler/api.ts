import { api, gonder } from "@/shared/api/istemci";
import type { Tercihler } from "./types";

export const tercihleriGetir = () => api<Tercihler>("/api/tercihler");
export const tercihleriSifirla = () => gonder<void>("/api/tercihler", "DELETE");
