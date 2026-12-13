import { ModelListesi } from "@/features/rehber";

export default async function Sayfa({ params }: { params: Promise<{ marka: string }> }) {
  const { marka } = await params;
  return <ModelListesi marka={decodeURIComponent(marka)} />;
}
