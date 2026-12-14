import { ChevronDown } from "lucide-react";
import { useId, type ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

type Props = {
  baslik: string; ozet: string; acik: boolean; degistir: () => void; hatali?: boolean; children: ReactNode;
};

/** Açılır kapanır form bölümü: kapalıyken başlığın altında seçimlerin özeti görünür. İçerik kapalıyken de bağlı
 * kalır (yazılanlar kaybolmaz), yalnız gizlenir. */
export function AcilirBolum({ baslik, ozet, acik, degistir, hatali = false, children }: Props) {
  const id = useId();
  return (
    <section aria-labelledby={`${id}-baslik`} data-acik={acik}
             className={cn("rounded-kart border bg-kart shadow-kart", hatali ? "border-kirmizi" : "border-cizgi")}>
      <h2 id={`${id}-baslik`} className="m-0">
        <button type="button" aria-expanded={acik} aria-controls={`${id}-icerik`} onClick={degistir}
                className="flex w-full items-center gap-3 px-4 py-3 text-left sm:px-5">
          <span className="min-w-0 flex-1">
            <span className="block font-baslik text-lg leading-tight font-semibold">{baslik}</span>
            {!acik && <span className={cn("mt-0.5 block truncate text-sm", hatali ? "text-kirmizi" : "text-soluk")}>
              {hatali ? "Düzeltilmesi gereken alan var" : ozet}
            </span>}
          </span>
          <ChevronDown aria-hidden className={cn("size-5 shrink-0 text-soluk transition-transform", acik && "rotate-180")} />
        </button>
      </h2>
      <div id={`${id}-icerik`} role="region" aria-labelledby={`${id}-baslik`} hidden={!acik}
           className="border-t border-cizgi px-4 pt-4 pb-5 sm:px-5">
        {children}
      </div>
    </section>
  );
}

/** Alanın altındaki hata satırı; `data-hata` ile ilk hatalı alana kaydırılır. */
export function AlanHatasi({ mesaj }: { mesaj?: string }) {
  if (!mesaj) return null;
  return <p data-hata role="alert" className="mt-1 text-sm text-kirmizi">{mesaj}</p>;
}
