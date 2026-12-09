import PiyasaSayfasi from "@/legacy/components/PiyasaSayfasi";

type Parametreler = { [k: string]: string | string[] | undefined };

export default async function Sayfa({ searchParams }: { searchParams: Promise<Parametreler> }) {
  const p = await searchParams;
  const model = Array.isArray(p.model) ? p.model[0] : p.model;
  return <PiyasaSayfasi baslangic={model ?? ""} />;
}
