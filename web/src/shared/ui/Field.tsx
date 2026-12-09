import { useId, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes,
  type TextareaHTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

const KUTU = "w-full rounded-dugme border border-cizgi bg-kart px-3 text-[15px] text-yazi placeholder:text-soluk " +
  "focus:border-plaka focus:outline-none disabled:opacity-60";

type FieldProps = { etiket: ReactNode; ipucu?: ReactNode; hata?: ReactNode; className?: string;
  children: ReactNode | ((id: string) => ReactNode) };

/** Etiketli form alanı; `children` işlev ise alan kimliğini alır. */
export function Field({ etiket, ipucu, hata, className, children }: FieldProps) {
  const id = useId();
  return (
    <div className={cn("flex min-w-0 flex-col gap-1.5", className)}>
      <label htmlFor={id} className="text-sm font-medium text-yazi">{etiket}</label>
      {typeof children === "function" ? children(id) : children}
      {hata ? <p className="text-sm text-kirmizi">{hata}</p> : ipucu ? <p className="text-sm text-soluk">{ipucu}</p> : null}
    </div>
  );
}

export function Input({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(KUTU, "h-11", className)} {...rest} />;
}

export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cn(KUTU, "h-11 pr-8", className)} {...rest}>{children}</select>;
}

export function Textarea({ className, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={cn(KUTU, "min-h-24 py-2.5", className)} {...rest} />;
}

type CheckboxProps = Omit<InputHTMLAttributes<HTMLInputElement>, "type"> & { etiket: ReactNode };

export function Checkbox({ etiket, className, ...rest }: CheckboxProps) {
  return (
    <label className={cn("inline-flex min-h-11 cursor-pointer items-center gap-2.5 text-[15px]", className)}>
      <input type="checkbox" className="size-5 shrink-0 accent-[var(--plaka)]" {...rest} />
      <span>{etiket}</span>
    </label>
  );
}
