import MaliyetAyarlariFormu from "@/legacy/components/MaliyetAyarlariFormu";

export default function Sayfa() {
  return (
    <>
      <h1>Maliyet ayarları</h1>
      <p className="soluk">İlan sayfalarındaki yıllık sahip olma maliyeti bu varsayımlarla hesaplanır.</p>
      <MaliyetAyarlariFormu />
    </>
  );
}
