import { cn } from "@/shared/lib/cn";
import { basHarfler, markaLogosu } from "../logolar";

type Props = { anahtar: string; ad: string | null; className?: string; dekoratif?: boolean };

/**
 * Marka logosu yazı rengini alır (açık/koyu temada okunur): SVG maske olarak boyanır.
 * Logosu olmayan markada aynı boyutta baş harfli rozet çıkar.
 */
export function MarkaLogosu({ anahtar, ad, className, dekoratif = false }: Props) {
  const yol = markaLogosu(anahtar);
  const ad_ = ad ?? anahtar;
  const erisim = dekoratif ? { "aria-hidden": true } : { role: "img", "aria-label": yol ? `${ad_} logosu` : ad_ };
  const kutu = "inline-flex size-10 shrink-0 items-center justify-center rounded-dugme border border-cizgi bg-zemin";
  if (yol) {
    return (
      <span {...erisim} className={cn(kutu, className)}>
        <span className="size-6 bg-yazi [mask:var(--logo)_center/contain_no-repeat]"
              style={{ "--logo": `url(${yol})` } as React.CSSProperties} />
      </span>
    );
  }
  return (
    <span {...erisim} className={cn(kutu, "font-baslik text-lg font-bold text-yazi", className)}>
      {basHarfler(ad, anahtar)}
    </span>
  );
}
