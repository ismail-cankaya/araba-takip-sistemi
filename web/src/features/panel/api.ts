import { api } from "@/shared/api/istemci";
import type { PanelVerisi } from "./types";

export const panelGetir = () => api<PanelVerisi>("/api/panel");
