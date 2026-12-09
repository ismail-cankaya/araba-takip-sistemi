"use client";

import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { AltMenu } from "./AltMenu";
import { DigerSayfasi } from "./DigerSayfasi";
import { SolMenu } from "./SolMenu";

/** Uygulama kabuğu: bilgisayarda sol menü, telefonda alt sekme çubuğu ve "Diğer" sayfası. */
export function AppShell({ durum, children }: { durum?: ReactNode; children: ReactNode }) {
  const pathname = usePathname() ?? "/";
  const [digerAcik, setDigerAcik] = useState(false);
  return (
    <>
      <SolMenu pathname={pathname} durum={durum} />
      <div className="min-h-dvh lg:pl-[248px]">
        <main className="mx-auto w-full max-w-[1200px] px-4 pt-4 pb-[calc(88px+env(safe-area-inset-bottom))]
                         sm:px-6 lg:px-10 lg:pt-8 lg:pb-12">
          {children}
        </main>
      </div>
      <AltMenu pathname={pathname} digerAcik={digerAcik} onDiger={() => setDigerAcik(true)} />
      <DigerSayfasi acik={digerAcik} onKapat={() => setDigerAcik(false)} pathname={pathname} durum={durum} />
    </>
  );
}
