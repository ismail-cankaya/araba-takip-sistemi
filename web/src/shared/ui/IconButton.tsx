import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { etiket: string; aktif?: boolean };

/** Yalnız simgeli 44×44 düğme; erişilebilir adı `etiket`. */
export function IconButton({ etiket, aktif, className, children, type = "button", ...rest }: Props) {
  return (
    <button type={type} aria-label={etiket} title={etiket} aria-pressed={aktif}
            className={cn("inline-flex size-11 shrink-0 items-center justify-center rounded-dugme text-soluk",
                          "hover:bg-zemin hover:text-yazi disabled:opacity-50 [&_svg]:size-5", className)}
            {...rest}>
      {children}
    </button>
  );
}
