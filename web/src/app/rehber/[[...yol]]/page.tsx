import { redirect } from "next/navigation";

/** Marka Rehberi artık Piyasa: eski /rehber/... bağlantıları aynı yere, yıl seçimiyle birlikte gider.
 * Marka ve marka listesi İlanlar sekmesinde; yalnız model sayfaları /piyasa altında kaldı. */
export default async function Sayfa({ params, searchParams }: {
  params: Promise<{ yol?: string[] }>;
  searchParams: Promise<{ yil?: string | string[] }>;
}) {
  const { yol = [] } = await params;
  const { yil } = await searchParams;
  if (yol.length < 2) redirect(yol[0] ? `/ilanlar?${new URLSearchParams({ marka: decodeURIComponent(yol[0]) })}` : "/ilanlar");
  const hedef = ["/piyasa", ...yol].join("/");
  redirect(typeof yil === "string" ? `${hedef}?yil=${encodeURIComponent(yil)}` : hedef);
}
