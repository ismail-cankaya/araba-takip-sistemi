import { Ellipsis } from "lucide-react";
import Link from "next/link";
import { cn } from "@/shared/lib/cn";
import { aktifMi, ALT_MENU, DIGER_MENU, type MenuOgesi } from "./menu";

function Sekme({ o, aktif }: { o: Pick<MenuOgesi, "ad" | "ikon">; aktif: boolean }) {
  return (
    <>
      <span className={cn("grid h-7 w-12 place-items-center rounded-full transition-colors",
                          aktif && "bg-sinyal text-sinyal-yazi")}>
        <o.ikon className="size-5" aria-hidden />
      </span>
      <span className={cn("text-[11px] leading-none", aktif ? "font-semibold text-yazi" : "text-soluk")}>{o.ad}</span>
    </>
  );
}

const HUCRE = "flex min-h-14 flex-1 flex-col items-center justify-center gap-1 pt-1.5 pb-1";

/** Telefonda (<1024 px) alt sekme çubuğu. */
export function AltMenu({ pathname, onDiger, digerAcik }: { pathname: string; onDiger: () => void; digerAcik: boolean }) {
  const digerAktif = digerAcik || DIGER_MENU.some((o) => aktifMi(o.yol, pathname));
  return (
    <nav aria-label="Alt menü"
         className="fixed inset-x-0 bottom-0 z-40 border-t border-cizgi bg-kart/95 pb-[env(safe-area-inset-bottom)]
                    backdrop-blur lg:hidden">
      <ul className="mx-auto flex max-w-xl">
        {ALT_MENU.map((o) => {
          const aktif = aktifMi(o.yol, pathname);
          return (
            <li key={o.yol} className="flex flex-1">
              <Link href={o.yol} aria-current={aktif ? "page" : undefined} className={HUCRE}><Sekme o={o} aktif={aktif} /></Link>
            </li>
          );
        })}
        <li className="flex flex-1">
          <button type="button" onClick={onDiger} aria-haspopup="dialog" aria-expanded={digerAcik} className={HUCRE}>
            <Sekme o={{ ad: "Diğer", ikon: Ellipsis }} aktif={digerAktif} />
          </button>
        </li>
      </ul>
    </nav>
  );
}
