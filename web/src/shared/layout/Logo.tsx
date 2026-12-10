import { TrendingDown } from "lucide-react";
import Link from "next/link";

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2.5 rounded-dugme py-1">
      <span className="grid size-8 place-items-center rounded-lg bg-sinyal text-sinyal-yazi">
        <TrendingDown className="size-5" strokeWidth={2.5} aria-hidden />
      </span>
      <span className="font-baslik text-lg leading-none font-bold tracking-tight">Araba Takip</span>
    </Link>
  );
}
