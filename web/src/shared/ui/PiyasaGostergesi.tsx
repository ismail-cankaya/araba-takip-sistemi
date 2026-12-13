import { tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { piyasaKonumu, piyasaMetni, piyasaSinifi } from "@/shared/lib/piyasa";

type Props = {
  sapma: number | null;
  adil: number | null;
  orneklem?: number | null;
  gereken?: number;
  kucuk?: boolean;
  className?: string;
  /** Detay taranmadıysa ucuzluk hasardan olabilir: göstergenin altına not düşülür. */
  detayEksik?: boolean;
};

const NOKTA = { ucuz: "bg-dusus", pahali: "bg-turuncu", notr: "bg-soluk" };
const YAZI = { ucuz: "text-dusus", pahali: "text-turuncu", notr: "text-yazi" };

/** Fiyatın piyasa içindeki yeri: ray −%20…+%20, orta çizgi adil değer, sol bölge ucuz. */
export function PiyasaGostergesi({ sapma, adil, orneklem, gereken = 30, kucuk, className, detayEksik }: Props) {
  if (sapma == null || adil == null || !Number.isFinite(sapma)) {
    if (orneklem == null) return null;
    return (
      <p className={cn("text-soluk", kucuk ? "text-xs" : "text-sm", className)}>
        Piyasa değeri için {orneklem}/{gereken} ilan
      </p>
    );
  }
  const sinif = piyasaSinifi(sapma);
  return (
    <div className={cn("min-w-0", className)}>
      <div className={cn("relative rounded-full bg-ray", kucuk ? "h-1.5" : "h-2")}>
        <div className="absolute inset-y-0 left-0 w-[37.5%] rounded-l-full bg-ucuz-bolge" />
        <div aria-hidden className={cn("absolute top-1/2 left-1/2 w-px -translate-y-1/2 bg-soluk", kucuk ? "h-3" : "h-4")} />
        <div data-nokta aria-hidden style={{ left: `${piyasaKonumu(sapma)}%` }}
             className={cn("absolute top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-kart",
                           kucuk ? "size-3" : "size-4", NOKTA[sinif])} />
      </div>
      <div className={cn("mt-1.5 flex flex-wrap items-baseline justify-between gap-x-3", kucuk ? "text-xs" : "text-sm")}>
        <span className={cn("font-semibold", YAZI[sinif])}>{piyasaMetni(sapma)}</span>
        <span className="rakam text-soluk">adil {tl(adil)}</span>
      </div>
      {detayEksik && (
        <p className={cn("mt-1 text-turuncu", kucuk ? "text-xs" : "text-sm")}>
          Detay taranmadı, hasar bilgisi yok: fiyat farkı hasardan olabilir.
        </p>
      )}
    </div>
  );
}
