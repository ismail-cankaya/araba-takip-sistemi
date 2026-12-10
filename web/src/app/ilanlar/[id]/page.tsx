import { notFound } from "next/navigation";
import { IlanDetayEkrani } from "@/features/ilan-detay";

export default async function Sayfa({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const n = Number(id);
  if (!Number.isInteger(n) || n <= 0) notFound();
  return <IlanDetayEkrani id={n} />;
}
