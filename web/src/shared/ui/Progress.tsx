import { cn } from "@/shared/lib/cn";

export function Progress({ oran, className, etiket }: { oran: number; className?: string; etiket?: string }) {
  const yuzde = Math.round(Math.min(1, Math.max(0, oran)) * 100);
  return (
    <div role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={yuzde} aria-label={etiket}
         className={cn("h-1.5 overflow-hidden rounded-full bg-ray", className)}>
      <div className="h-full rounded-full bg-plaka transition-[width]" style={{ width: `${yuzde}%` }} />
    </div>
  );
}
