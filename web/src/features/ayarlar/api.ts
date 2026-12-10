import { api, gonder } from "@/shared/api/istemci";
import type { HasarTercihi } from "@/shared/lib/hasar";

export { ayarlariGetir, ayarlariYaz, girisBaslat, oturumGetir } from "@/features/taramalar";

export const hasarTercihiGetir = () => api<HasarTercihi>("/api/hasar-tercihi");
export const hasarTercihiYaz = (t: HasarTercihi) => gonder<HasarTercihi>("/api/hasar-tercihi", "PUT", t);
