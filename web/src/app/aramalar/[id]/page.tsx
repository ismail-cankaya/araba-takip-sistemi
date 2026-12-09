import { notFound } from "next/navigation";
import { AramaFormu } from "@/features/aramalar";

export default async function Sayfa({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const n = Number(id);
  if (!Number.isInteger(n) || n <= 0) notFound();
  return <AramaFormu id={n} />;
}
