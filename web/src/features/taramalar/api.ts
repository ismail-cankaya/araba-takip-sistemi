import { api, ApiHatasi, gonder } from "@/shared/api/istemci";
import type { AnalizKuyrugu, EksikDetaySatiri, GenelTaramaAyarlari, SiteOturumu, TaramaIsi, TaramaModu, TaramaSitesi } from "./types";

export const taramalariGetir = (adet: number) => api<TaramaIsi[]>(`/api/taramalar?adet=${adet}`);
export const isIslemi = (id: number, ad: "iptal" | "devam") => gonder<TaramaIsi>(`/api/taramalar/${id}/${ad}`, "POST");
export const ayarlariGetir = () => api<GenelTaramaAyarlari>("/api/taramalar/ayarlar");
export const ayarlariYaz = (a: GenelTaramaAyarlari) => gonder<GenelTaramaAyarlari>("/api/taramalar/ayarlar", "PUT", a);
export const oturumGetir = () => api<Record<string, SiteOturumu>>("/api/taramalar/oturum");
export const eksikDetaylariGetir = () => api<EksikDetaySatiri[]>("/api/taramalar/eksik");
export const analizKuyruguGetir = () => api<AnalizKuyrugu>("/api/analiz/kuyruk");
export const analizKuyruguCalistir = () => gonder<{ baslatildi: boolean }>("/api/analiz/kuyruk/calistir", "POST");
export const girisBaslat = () => gonder<TaramaIsi>("/api/taramalar/giris", "POST");

export type BaslatSonucu = { tamam: true } | { tamam: false; mesaj: string; zorla_gerekli: boolean };

/** Elle tarama: 409'da "yine de tara" gerekip gerekmediğini de döndürür. */
export async function taramaBaslat(arama_id: number, mod: TaramaModu | "eksik", siteler: TaramaSitesi[], zorla = false):
  Promise<BaslatSonucu> {
  try {
    await gonder<TaramaIsi[]>("/api/taramalar", "POST", { arama_id, mod, siteler, zorla });
    return { tamam: true };
  } catch (e) {
    if (!(e instanceof ApiHatasi)) throw e;
    const govde = e.govde as { zorla_gerekli?: boolean } | null;
    return { tamam: false, mesaj: e.message, zorla_gerekli: !!govde?.zorla_gerekli };
  }
}
