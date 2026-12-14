import { Badge, type BadgeTon } from "@/shared/ui";
import type { RiskRozeti } from "../types";

const TON: Record<RiskRozeti["ton"], BadgeTon> = { iyi: "dusus", dikkat: "dikkat", kotu: "kotu", notr: "notr" };

/** Risk rozetleri; açıklama (alıntı ya da çelişki) üzerine gelince ve ekran okuyucuda okunur. */
export function RiskRozetleri({ rozetler }: { rozetler: RiskRozeti[] | undefined }) {
  if (!rozetler?.length) return null;
  return (
    <ul className="relative z-10 flex flex-wrap gap-1" aria-label="Risk bilgileri">
      {rozetler.map((r) => (
        <li key={r.tur} title={r.aciklama ?? undefined}>
          <Badge ton={TON[r.ton]}>
            {r.metin}
            {r.aciklama && <span className="sr-only">: {r.aciklama}</span>}
          </Badge>
        </li>
      ))}
    </ul>
  );
}
