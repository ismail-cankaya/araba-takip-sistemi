import IlanlarSayfasi from "@/legacy/components/IlanlarSayfasi";

type Parametreler = { [k: string]: string | string[] | undefined };
const tek = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v) ?? "";

export default async function Sayfa({ searchParams }: { searchParams: Promise<Parametreler> }) {
  const p = await searchParams;
  return (
    <IlanlarSayfasi
      baslangic={{
        arama_id: tek(p.arama_id),
        siralama: tek(p.siralama) || "yeni",
        kaynak: tek(p.kaynak),
        sadece_takip: tek(p.sadece_takip) === "true",
        ilgilenmiyorum_gizle: tek(p.ilgilenmiyorum_gizle) !== "false",
        sayfa: Number(tek(p.sayfa)) || 1,
      }}
    />
  );
}
