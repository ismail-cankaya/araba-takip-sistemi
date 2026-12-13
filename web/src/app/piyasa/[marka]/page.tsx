import { redirect } from "next/navigation";

/** Marka piyasası artık İlanlar sekmesinde, marka sekmesi seçili olarak. */
export default async function Sayfa({ params }: { params: Promise<{ marka: string }> }) {
  const { marka } = await params;
  redirect(`/ilanlar?${new URLSearchParams({ marka: decodeURIComponent(marka) })}`);
}
