import { HasarTercihleri } from "./HasarTercihleri";
import { SahibindenOturumu } from "./SahibindenOturumu";
import { TaramaAyarFormu } from "./TaramaAyarFormu";

export function AyarlarEkrani() {
  return (
    <div className="flex flex-col gap-4">
      <h1 className="font-baslik text-3xl font-bold tracking-tight">Ayarlar</h1>
      <HasarTercihleri />
      <TaramaAyarFormu />
      <SahibindenOturumu />
    </div>
  );
}
