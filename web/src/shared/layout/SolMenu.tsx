import Link from "next/link";
import type { ReactNode } from "react";
import { cn } from "@/shared/lib/cn";
import { Logo } from "./Logo";
import { aktifMi, MENU } from "./menu";

/** Bilgisayarda (≥1024 px) gruplanmış sol menü; altta çalışan taramanın durumu. */
export function SolMenu({ pathname, durum }: { pathname: string; durum?: ReactNode }) {
  return (
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-[248px] flex-col border-r border-cizgi bg-kart lg:flex">
      <div className="px-5 pt-5 pb-4"><Logo /></div>
      <nav aria-label="Ana menü" className="flex-1 overflow-y-auto px-3 pb-4">
        {MENU.map((g, i) => (
          <div key={g.grup ?? i} className={cn("mt-4 first:mt-0", g.grup === null && "mt-5 border-t border-cizgi pt-4")}>
            {g.grup && <p className="px-3 pb-1.5 text-xs font-medium text-soluk">{g.grup}</p>}
            <ul className="space-y-0.5">
              {g.ogeler.map((o) => {
                const aktif = aktifMi(o.yol, pathname);
                return (
                  <li key={o.yol}>
                    <Link href={o.yol} aria-current={aktif ? "page" : undefined}
                          className={cn("flex h-10 items-center gap-3 rounded-[10px] px-3 text-[15px]",
                                        aktif ? "bg-zemin font-semibold text-yazi" : "text-soluk hover:bg-zemin hover:text-yazi")}>
                      <o.ikon className={cn("size-[18px] shrink-0", aktif && "text-yazi")} aria-hidden />
                      {o.ad}
                      {aktif && <span aria-hidden className="ml-auto h-5 w-1 rounded-full bg-sinyal" />}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
      {durum && <div className="border-t border-cizgi p-3 empty:hidden">{durum}</div>}
    </aside>
  );
}
