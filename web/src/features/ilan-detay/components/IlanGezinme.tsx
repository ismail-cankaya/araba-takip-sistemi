"use client";

import { ChevronLeft, ChevronRight, Loader2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { detayYolu, type IlanOzet } from "@/features/ilanlar";
import { sayi } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { dugmeSinifi } from "@/shared/ui";
import type { Komsular } from "../komsular";

const ad = (i: IlanOzet) => i.model_adi ?? "Adsız ilan";

/** Yazı alanında, seçim kutusunda ya da sekme listesindeyken ok tuşları onlarındır. */
function tusBizimMi(e: KeyboardEvent) {
  if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return false;
  const h = e.target as HTMLElement | null;
  if (!h || !(h instanceof HTMLElement)) return true;
  return !(h.isContentEditable || h.closest("input, textarea, select, [role=tablist], [role=slider], [role=menu], dialog"));
}

/** Önceki/sonraki ilana gitme; ← → tuşlarıyla da çalışır. */
export function useIlanGezinme(k: Komsular, liste: string) {
  const router = useRouter();
  const git = (i: IlanOzet | null) => i && router.replace(detayYolu(i.id, liste));
  const oncekiId = k.onceki?.id;
  const sonrakiId = k.sonraki?.id;
  useEffect(() => {
    function tus(e: KeyboardEvent) {
      if (!tusBizimMi(e)) return;
      const hedef = e.key === "ArrowLeft" ? oncekiId : e.key === "ArrowRight" ? sonrakiId : undefined;
      if (hedef == null) return;
      e.preventDefault();
      router.replace(detayYolu(hedef, liste));
    }
    window.addEventListener("keydown", tus);
    return () => window.removeEventListener("keydown", tus);
  }, [oncekiId, sonrakiId, liste, router]);
  return { onceki: () => git(k.onceki), sonraki: () => git(k.sonraki) };
}

function Sira({ k, className }: { k: Komsular; className?: string }) {
  if (k.sira == null) return null;
  return (
    <span className={cn("rakam text-sm whitespace-nowrap text-soluk", className)}>
      {sayi(k.sira)}{k.toplam != null && ` / ${sayi(k.toplam)}`}
    </span>
  );
}

type Props = { k: Komsular; liste: string; onceki: () => void; sonraki: () => void };

/** Bilgisayarda içeriğin üstünde: listeye dönüş, sıra ve önceki/sonraki düğmeleri. */
export function GezinmeCubugu({ k, liste, onceki, sonraki }: Props) {
  const gorunur = k.onceki || k.sonraki || k.sira != null;
  return (
    <nav aria-label="İlanlar arasında gezinme" className="mb-4 hidden items-center justify-between gap-3 lg:flex">
      <Link href={liste ? `/ilanlar?${liste}` : "/ilanlar"} className="inline-flex items-center gap-1 font-medium text-plaka hover:underline">
        <ChevronLeft className="size-4" aria-hidden />İlanlara dön
      </Link>
      {gorunur && (
        <div className="flex items-center gap-2">
          <Sira k={k} className="mr-1" />
          <button type="button" onClick={onceki} disabled={!k.onceki} className={dugmeSinifi("ikincil")}
                  title={k.onceki ? `${ad(k.onceki)} (←)` : undefined}>
            <ChevronLeft className="size-4" aria-hidden />Önceki ilan
          </button>
          <button type="button" onClick={sonraki} disabled={!k.sonraki} className={dugmeSinifi("ikincil")}
                  title={k.sonraki ? `${ad(k.sonraki)} (→)` : undefined} aria-busy={k.bekleniyor || undefined}>
            Sonraki ilan
            {k.bekleniyor && !k.sonraki
              ? <Loader2 className="size-4 animate-spin" aria-hidden />
              : <ChevronRight className="size-4" aria-hidden />}
          </button>
        </div>
      )}
    </nav>
  );
}

const YUVARLAK = "grid size-11 place-items-center rounded-full text-yazi disabled:opacity-40";

/** Telefonda fotoğrafın sağ üstünde önceki/sonraki düğmeleri. */
export function GezinmeDugmeleri({ k, onceki, sonraki }: Omit<Props, "liste">) {
  if (!k.onceki && !k.sonraki) return null;
  return (
    <nav aria-label="İlanlar arasında gezinme"
         className="absolute top-[max(12px,env(safe-area-inset-top))] right-3 flex items-center rounded-full bg-kart/90
                    shadow-md backdrop-blur lg:hidden">
      <button type="button" onClick={onceki} disabled={!k.onceki} aria-label="Önceki ilan" className={YUVARLAK}>
        <ChevronLeft className="size-6" aria-hidden />
      </button>
      <Sira k={k} className="px-0.5 text-xs text-yazi" />
      <button type="button" onClick={sonraki} disabled={!k.sonraki} aria-label="Sonraki ilan" className={YUVARLAK}>
        <ChevronRight className="size-6" aria-hidden />
      </button>
    </nav>
  );
}
