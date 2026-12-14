import Link from "next/link";
import { ChevronLeft, ChevronRight } from "lucide-react";

export function KartIzgarasi({ children }: { children: React.ReactNode }) {
  return <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{children}</ul>;
}

export function PiyasaKarti({ href, baslik, alt }: { href: string; baslik: string; alt: string }) {
  return (
    <li>
      <Link href={href} className="flex items-center justify-between gap-3 rounded-kart border border-cizgi bg-kart p-4 shadow-kart
                                   transition-colors hover:border-soluk">
        <span className="min-w-0 flex-1">
          <span className="block truncate font-baslik text-xl font-semibold">{baslik}</span>
          <span className="rakam block text-sm text-soluk">{alt}</span>
        </span>
        <ChevronRight className="size-5 shrink-0 text-soluk" aria-hidden />
      </Link>
    </li>
  );
}

export function GeriBaglantisi({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="inline-flex items-center gap-1 text-sm text-soluk hover:text-yazi">
      <ChevronLeft className="size-4" aria-hidden />{children}
    </Link>
  );
}
