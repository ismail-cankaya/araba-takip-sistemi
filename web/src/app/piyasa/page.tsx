import { redirect } from "next/navigation";

/** Piyasa artık İlanlar sekmesinde. Eski `/piyasa?model=marka/model` bağlantıları model sayfasına gider. */
export default async function Sayfa({ searchParams }: { searchParams: Promise<{ model?: string | string[] }> }) {
  const { model } = await searchParams;
  const [marka, ad] = typeof model === "string" ? model.split("/") : [];
  if (marka && ad) redirect(`/piyasa/${encodeURIComponent(marka)}/${encodeURIComponent(ad)}`);
  redirect("/ilanlar");
}
