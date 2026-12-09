import type { ElementType, HTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

type Props = HTMLAttributes<HTMLElement> & { as?: ElementType };

export function Card({ as: Etiket = "div", className, ...rest }: Props) {
  return <Etiket className={cn("rounded-kart border border-cizgi bg-kart shadow-kart", className)} {...rest} />;
}
