import { cn } from "@/shared/lib/cn";
import { basHarfler, markaLogosu } from "../logolar";

type Boyut = "mini" | "kucuk" | "orta" | "buyuk";
type Props = { anahtar: string; ad: string | null; className?: string; dekoratif?: boolean; boyut?: Boyut };

/** Kutu her iki durumda aynı boyda: logo da baş harf de bu alanı doldurur. */
const KUTU: Record<Boyut, string> = {
  mini: "size-6",
  kucuk: "size-10 rounded-dugme border border-cizgi bg-zemin",
  orta: "size-10 sm:size-11",
  buyuk: "size-16 sm:size-20",
};
const LOGO: Record<Boyut, string> = { mini: "size-5", kucuk: "size-6", orta: "size-full", buyuk: "size-full" };
const HARF: Record<Boyut, string> = {
  mini: "rounded-full border border-current text-xs",
  kucuk: "text-lg",
  orta: "rounded-full border-2 border-cizgi bg-zemin text-lg",
  buyuk: "rounded-full border-2 border-cizgi bg-zemin text-2xl sm:text-3xl",
};

/**
 * Marka logosu yazı rengini alır (açık/koyu temada okunur): SVG maske olarak boyanır.
 * Logosu olmayan markada aynı boyutta baş harfli rozet çıkar.
 */
export function MarkaLogosu({ anahtar, ad, className, dekoratif = false, boyut = "kucuk" }: Props) {
  const yol = markaLogosu(anahtar);
  const ad_ = ad ?? anahtar;
  const erisim = dekoratif ? { "aria-hidden": true } : { role: "img", "aria-label": yol ? `${ad_} logosu` : ad_ };
  const kutu = cn("inline-flex shrink-0 items-center justify-center", KUTU[boyut]);
  if (yol) {
    return (
      <span {...erisim} data-boyut={boyut} className={cn(kutu, className)}>
        <span className={cn(LOGO[boyut], "bg-yazi [mask:var(--logo)_center/contain_no-repeat]")}
              style={{ "--logo": `url(${yol})` } as React.CSSProperties} />
      </span>
    );
  }
  return (
    <span {...erisim} data-boyut={boyut} className={cn(kutu, "font-baslik font-bold text-yazi", HARF[boyut], className)}>
      {basHarfler(ad, anahtar)}
    </span>
  );
}
