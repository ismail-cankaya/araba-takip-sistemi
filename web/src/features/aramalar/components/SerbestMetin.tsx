"use client";

import { Sparkles } from "lucide-react";
import { useState } from "react";
import { Button, HataKutusu, Textarea } from "@/shared/ui";
import { useSerbestCevir } from "../hooks";
import type { SerbestSonuc } from "../types";
import { HasarOnerisi } from "./HasarOnerisi";

/** "2018 sonrası dizel Passat…" cümlesini filtrelere çevirir. */
export function SerbestMetin({ onCevrildi }: { onCevrildi: (s: SerbestSonuc, cumle: string) => void }) {
  const [cumle, setCumle] = useState("");
  const cevir = useSerbestCevir();
  const sonuc = cevir.data;
  return (
    <div>
      <p className="font-medium">Cümleyle anlat</p>
      <p className="mb-2 text-sm text-soluk">Ne aradığınızı yazın; filtreler doldurulur, bölümlerde kontrol edip kaydedersiniz.</p>
      <Textarea aria-label="Aradığınız araç" rows={2} value={cumle} onChange={(e) => setCumle(e.target.value)}
                placeholder="ör. 2018 sonrası, dizel Passat, 150 bin km altı, 1,5 milyon altı, otomatik" />
      <Button className="mt-2" disabled={cumle.trim().length < 3} yukleniyor={cevir.isPending}
              onClick={() => cevir.mutate(cumle, { onSuccess: (s) => onCevrildi(s, cumle) })}>
        <Sparkles className="size-4" aria-hidden />Filtrelere çevir
      </Button>
      {sonuc && (
        <p className="mt-2 text-sm text-soluk">
          Filtreler dolduruldu ({sonuc.kaynak}).
          {sonuc.cevrilemeyen.length > 0 && <> Filtreye çevrilemeyen: {sonuc.cevrilemeyen.join(", ")}.</>}
        </p>
      )}
      {sonuc?.hasar_onerisi && <HasarOnerisi key={sonuc.hasar_aciklamalari.join("|")} oneri={sonuc.hasar_onerisi}
                                             aciklamalar={sonuc.hasar_aciklamalari} />}
      {cevir.isError && <HataKutusu hata={cevir.error} className="mt-2" />}
    </div>
  );
}
