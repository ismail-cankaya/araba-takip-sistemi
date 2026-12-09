import { ChevronRight } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { cn } from "@/shared/lib/cn";
import { Sheet } from "@/shared/ui";
import { aktifMi, DIGER_MENU } from "./menu";

type Props = { acik: boolean; onKapat: () => void; pathname: string; durum?: ReactNode };

/** Telefonda alt çubuğa sığmayan sayfalar. */
export function DigerSayfasi({ acik, onKapat, pathname, durum }: Props) {
  return (
    <Sheet acik={acik} onKapat={onKapat} baslik="Diğer">
      {durum && <div className="mb-3 empty:hidden">{durum}</div>}
      <ul className="-mx-1">
        {DIGER_MENU.map((o) => {
          const aktif = aktifMi(o.yol, pathname);
          return (
            <li key={o.yol}>
              <Link href={o.yol} onClick={onKapat} aria-current={aktif ? "page" : undefined}
                    className={cn("flex h-13 items-center gap-3 rounded-dugme px-3 text-base",
                                  aktif ? "bg-zemin font-semibold" : "hover:bg-zemin")}>
                <o.ikon className="size-5 text-soluk" aria-hidden />
                {o.ad}
                <ChevronRight className="ml-auto size-4 text-soluk" aria-hidden />
              </Link>
            </li>
          );
        })}
      </ul>
    </Sheet>
  );
}
