"use client";

import { Sparkles } from "lucide-react";
import { Bolum, Button, HataKutusu, Skeleton } from "@/shared/ui";
import { useAiSorulari, useSorular } from "../hooks";

const Liste = ({ ogeler }: { ogeler: string[] }) => (
  <ol className="flex list-decimal flex-col gap-1.5 pl-5 marker:text-soluk">{ogeler.map((q) => <li key={q}>{q}</li>)}</ol>
);

export function SaticiSorulari({ id }: { id: number }) {
  const s = useSorular(id);
  const ai = useAiSorulari(id);
  return (
    <Bolum baslik="Satıcıya sorulacaklar">
      {s.isPending ? <Skeleton className="h-24" /> : s.isError ? <HataKutusu hata={s.error} /> : (
        <>
          <Liste ogeler={s.data.kural} />
          {s.data.ai && (
            <>
              <h3 className="mt-4 mb-2 font-semibold">Bu araca özel</h3>
              <Liste ogeler={s.data.ai} />
            </>
          )}
          {!s.data.ai && (s.data.ai_kullanilabilir ? (
            <Button className="mt-3" yukleniyor={ai.isPending} onClick={() => ai.mutate()}>
              <Sparkles className="size-4" aria-hidden />Araca özel sorular üret
            </Button>
          ) : (
            <p className="mt-3 text-sm text-soluk">Araca özel sorular için .env dosyasına ANTHROPIC_API_KEY ekleyin.</p>
          ))}
          {ai.isError && <HataKutusu hata={ai.error} className="mt-3" />}
        </>
      )}
    </Bolum>
  );
}
