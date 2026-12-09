import { useId, type ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

type Props = { baslik: string; aciklama?: ReactNode; eylem?: ReactNode; className?: string; children: ReactNode };

/** Başlıklı kart bölümü (erişilebilir bölge). */
export function Bolum({ baslik, aciklama, eylem, className, children }: Props) {
  const id = useId();
  return (
    <section aria-labelledby={id} className={cn("rounded-kart border border-cizgi bg-kart p-4 shadow-kart sm:p-5", className)}>
      <div className="mb-3 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 id={id} className="font-baslik text-lg leading-tight font-semibold">{baslik}</h2>
          {aciklama && <p className="mt-1 text-sm text-soluk">{aciklama}</p>}
        </div>
        {eylem}
      </div>
      {children}
    </section>
  );
}

/** Etiket–değer listesi. */
export function Ozellikler({ satirlar, className }: { satirlar: [string, ReactNode][]; className?: string }) {
  return (
    <dl className={cn("grid grid-cols-[minmax(0,auto)_minmax(0,1fr)] gap-x-4 gap-y-2 text-[15px]", className)}>
      {satirlar.map(([e, d]) => (
        <div key={e} className="contents">
          <dt className="text-soluk">{e}</dt>
          <dd className="min-w-0 break-words">{d}</dd>
        </div>
      ))}
    </dl>
  );
}
