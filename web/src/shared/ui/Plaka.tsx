import { cn } from "@/shared/lib/cn";

/** Kaynak etiketi: küçük Türk plakası (solda mavi TR şeridi). */
export function Plaka({ kaynak, className }: { kaynak: string; className?: string }) {
  return (
    <span className={cn("inline-flex h-5 items-stretch overflow-hidden rounded-[4px] border border-cizgi bg-kart",
                        "font-baslik text-[11px] leading-none", className)}>
      <span className="flex items-center bg-plaka px-1 font-semibold text-kart">TR</span>
      <span className="flex items-center px-1.5 font-semibold tracking-wide text-yazi">{kaynak}</span>
    </span>
  );
}
