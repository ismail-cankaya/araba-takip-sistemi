import IlanDetaySayfasi from "@/legacy/components/IlanDetaySayfasi";

export default async function Sayfa({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <IlanDetaySayfasi id={id} />;
}
