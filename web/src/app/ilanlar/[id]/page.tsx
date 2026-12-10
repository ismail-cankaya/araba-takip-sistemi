import { notFound } from "next/navigation";
import { IlanDetayEkrani } from "@/features/ilan-detay";

type Sorgu = Record<string, string | string[] | undefined>;

/** Detaya hangi listeden gelindiyse onun filtre sorgusu (önceki/sonraki ilan için). */
function listeSorgusu(s: Sorgu): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(s)) {
    for (const d of Array.isArray(v) ? v : v == null ? [] : [v]) p.append(k, d);
  }
  return p.toString();
}

export default async function Sayfa({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Sorgu>;
}) {
  const { id } = await params;
  const n = Number(id);
  if (!Number.isInteger(n) || n <= 0) notFound();
  return <IlanDetayEkrani id={n} liste={listeSorgusu(await searchParams)} />;
}
