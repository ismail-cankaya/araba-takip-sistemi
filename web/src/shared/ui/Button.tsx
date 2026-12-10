import { Loader2 } from "lucide-react";
import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

export type ButtonVaryant = "birincil" | "ikincil" | "hayalet" | "tehlike";

const VARYANT: Record<ButtonVaryant, string> = {
  birincil: "bg-yazi text-kart hover:opacity-90",
  ikincil: "bg-kart text-yazi border border-cizgi hover:bg-zemin",
  hayalet: "text-yazi hover:bg-zemin",
  tehlike: "bg-kart text-kirmizi border border-cizgi hover:bg-zemin",
};

export function dugmeSinifi(varyant: ButtonVaryant = "ikincil", boyut: "orta" | "buyuk" = "orta") {
  return cn(
    "inline-flex items-center justify-center gap-2 rounded-dugme font-medium whitespace-nowrap select-none",
    "transition-colors disabled:opacity-50 disabled:pointer-events-none",
    boyut === "buyuk" ? "h-12 px-5 text-base" : "h-11 px-4 text-[15px]",
    VARYANT[varyant],
  );
}

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  varyant?: ButtonVaryant;
  boyut?: "orta" | "buyuk";
  yukleniyor?: boolean;
};

export function Button({ varyant, boyut, yukleniyor, className, children, disabled, type = "button", ...rest }: Props) {
  return (
    <button type={type} className={cn(dugmeSinifi(varyant, boyut), className)} disabled={disabled || yukleniyor}
            aria-busy={yukleniyor || undefined} {...rest}>
      {yukleniyor && <Loader2 className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}
