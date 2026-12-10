import { piyasaMetni, piyasaSinifi } from "@/shared/lib/piyasa";
import { Badge } from "./Badge";

/** Küçük piyasa rozeti: "Piyasanın %12 altında". */
export function PiyasaRozeti({ sapma }: { sapma: number | null | undefined }) {
  if (sapma == null) return null;
  const s = piyasaSinifi(sapma);
  return <Badge ton={s === "ucuz" ? "dusus" : s === "pahali" ? "dikkat" : "notr"}>{piyasaMetni(sapma)}</Badge>;
}
