import AramaFormu from "@/legacy/components/AramaFormu";

export default async function Sayfa({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <AramaFormu id={id} />;
}
