import { cn } from "@/shared/lib/cn";
import { Bolum, Card } from "@/shared/ui";
import { egilimMetni } from "../egilim";
import type { PiyasaOzeti } from "../types";

export function Kutucuk({ ad, deger }: { ad: string; deger: string }) {
  return (
    <Card className="p-4">
      <p className="text-sm text-soluk">{ad}</p>
      <p className="rakam mt-1 font-baslik text-2xl font-bold">{deger}</p>
    </Card>
  );
}

export function EgilimBolumu({ p }: { p: PiyasaOzeti }) {
  const e = p.egilim;
  const renk = e.durum === "dusuyor" ? "text-dusus" : e.durum === "yukseliyor" ? "text-kirmizi" : "";
  return (
    <Bolum baslik="Ne zaman almalı?">
      {e.aylik_yuzde != null && <p className={cn("font-baslik text-xl font-bold", renk)}>{egilimMetni(e.aylik_yuzde)}</p>}
      <p className="mt-1">{e.yorum}</p>
      <p className="mt-2 text-sm text-soluk">
        Son {Math.max(e.hafta_sayisi, 1)} haftanın medyan ilan fiyatına göre. Mevsimsel etkiler için en az bir yıllık veri gerekir; tek bir
        haftadaki az sayıda ilan eğilimi yanıltabilir.
      </p>
    </Bolum>
  );
}
