import type { ReactNode } from "react";

/** Geçiş dönemi: eski sayfaların stilleri yalnızca bu kabın içinde geçerli. */
export function Eski({ children }: { children: ReactNode }) {
  return <div className="eski">{children}</div>;
}
