import { CalendarClock, ExternalLink, Pencil } from "lucide-react";
import Link from "next/link";
import { TaramaDugmeleri, type TaramaSitesi } from "@/features/taramalar";
import { sayi, tarihSaat } from "@/shared/lib/bicim";
import { Badge, Card, dugmeSinifi } from "@/shared/ui";
import { filtreOzeti, programOzeti } from "../program";
import { FILTRE_ADLARI, type Arama } from "../types";

function siteler(a: Arama): TaramaSitesi[] {
  const s: TaramaSitesi[] = [];
  if (a.arabam_linkleri.length) s.push("arabam");
  if (a.linkler.sahibinden.length) s.push("sahibinden");
  return s;
}

export function AramaKarti({ a }: { a: Arama }) {
  const linkler = [
    ...a.arabam_linkleri.map((l, i) => ({ l, ad: `arabam.com${a.arabam_linkleri.length > 1 ? ` (${i + 1})` : ""}` })),
    ...a.linkler.sahibinden.map((l, i) => ({ l, ad: `sahibinden.com${a.linkler.sahibinden.length > 1 ? ` (${i + 1})` : ""}` })),
  ];
  return (
    <Card as="article" className="flex flex-col gap-3 p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="flex flex-wrap items-center gap-2 font-baslik text-xl font-bold">
            {a.ad}{!a.aktif && <Badge ton="notr">Pasif</Badge>}
          </h2>
          <p className="mt-0.5 text-soluk">{filtreOzeti(a)}</p>
        </div>
        <Link href={`/aramalar/${a.id}`} className={dugmeSinifi("ikincil")} aria-label={`${a.ad} aramasını düzenle`}>
          <Pencil className="size-4" aria-hidden /><span className="hidden sm:inline">Düzenle</span>
        </Link>
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
        <Link href={`/ilanlar?arama_id=${a.id}`} className="font-semibold text-plaka hover:underline">{sayi(a.ilan_sayisi)} ilan</Link>
        <span className="text-soluk">Son kayıt: {tarihSaat(a.son_kayit)}</span>
      </div>
      <p className="flex items-start gap-2 text-sm">
        <CalendarClock className="mt-0.5 size-4 shrink-0 text-soluk" aria-hidden />
        <span>
          {a.otomatik ? <>Otomatik tarama: {programOzeti(a.program)}</> : <>Hatırlatma: {a.bildirim ? a.saatler.join(", ") || "saat yok" : "kapalı"}</>}
        </span>
      </p>
      <TaramaDugmeleri aramaId={a.id} siteler={siteler(a)} />
      {linkler.length > 0 && (
        <div className="flex flex-wrap gap-x-4 gap-y-1 border-t border-cizgi pt-3 text-sm">
          {linkler.map(({ l, ad }) => (
            <a key={l} href={l} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center gap-1 text-plaka hover:underline">
              {ad}&apos;da aç<ExternalLink className="size-3.5" aria-hidden />
            </a>
          ))}
        </div>
      )}
      {a.yerel_filtreler.length > 0 && (
        <p className="text-xs text-soluk">Sitede uygulanmayan filtreler: {a.yerel_filtreler.map((x) => FILTRE_ADLARI[x] ?? x).join(", ")}</p>
      )}
    </Card>
  );
}
