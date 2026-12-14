"use client";

import { CircleAlert, CircleCheck, Info } from "lucide-react";
import { useState } from "react";
import { tarihSaat } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { Bolum, Button, HataKutusu, Textarea } from "@/shared/ui";
import { aciklamaBulgulari, type Bulgu } from "../bulgular";
import { useAciklamaAnalizi } from "../hooks";
import type { IlanDetay } from "../types";

const IKON = { iyi: CircleCheck, dikkat: CircleAlert, bilgi: Info };
const RENK = { iyi: "text-dusus", dikkat: "text-turuncu", bilgi: "text-soluk" };

function Satir({ b }: { b: Bulgu }) {
  const Ikon = IKON[b.ton];
  return (
    <li className="flex gap-2.5">
      <Ikon className={cn("mt-0.5 size-[18px] shrink-0", RENK[b.ton])} aria-hidden />
      <div className="min-w-0">
        <span className={cn(b.ton === "dikkat" && "font-medium")}>{b.baslik}</span>
        {b.ayrinti && <span className="block text-sm text-soluk">{b.ayrinti}</span>}
        {b.alinti && (
          <q className="block text-sm italic text-soluk">
            {b.alinti}
            {b.yontem === "model" && <span className="ml-1.5 not-italic text-xs">(yerel model, metinde doğrulandı)</span>}
          </q>
        )}
      </div>
    </li>
  );
}

function AnalizFormu({ ilan, onBitti }: { ilan: IlanDetay; onBitti?: () => void }) {
  const [metin, setMetin] = useState("");
  const analiz = useAciklamaAnalizi(ilan.id);
  return (
    <form className="mt-3 flex flex-col gap-2" onSubmit={(e) => {
      e.preventDefault();
      analiz.mutate({ kaynak: ilan.kaynak, url: ilan.url, metin }, { onSuccess: () => { setMetin(""); onBitti?.(); } });
    }}>
      <Textarea aria-label="İlan açıklaması" value={metin} onChange={(e) => setMetin(e.target.value)} rows={5}
                placeholder="İlan açıklamasını buraya yapıştırın" />
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" yukleniyor={analiz.isPending} disabled={metin.trim().length < 20}>Açıklamayı analiz et</Button>
        <span className="text-sm text-soluk">Yerel modelle okunur; orijinal metin yalnızca bu bilgisayarda saklanır.</span>
      </div>
      {analiz.isError && <HataKutusu hata={analiz.error} />}
    </form>
  );
}

export function AciklamaBulgulari({ ilan }: { ilan: IlanDetay }) {
  const [formAcik, setFormAcik] = useState(false);
  const a = ilan.aciklama;
  if (!a) {
    return (
      <Bolum baslik="Açıklamadaki bilgiler">
        <p className="text-soluk">
          Açıklama henüz okunmadı. Detaylı tarama açıklamayı kendisi okur; isterseniz metni buraya yapıştırın: hasar,
          tramer, boya ve değişen bilgileri çıkarılır.
        </p>
        <AnalizFormu ilan={ilan} />
      </Bolum>
    );
  }
  return (
    <Bolum baslik="Açıklamadaki bilgiler"
           eylem={<Button varyant="hayalet" onClick={() => setFormAcik((x) => !x)}>{formAcik ? "Vazgeç" : "Yeniden analiz et"}</Button>}>
      {a.ozet && (
        <div className="mb-3 rounded-md bg-zemin p-3">
          <span className="block text-xs font-medium text-soluk">Yapay zekâ özeti</span>
          <p className="mt-0.5">{a.ozet}</p>
        </div>
      )}
      <ul className="flex flex-col gap-2.5">
        {aciklamaBulgulari(a.alanlar, a.bulgular).map((b, i) => <Satir key={`${b.baslik}-${i}`} b={b} />)}
      </ul>
      {a.ham_metin && (
        <details className="mt-3">
          <summary className="cursor-pointer text-sm font-medium">Orijinal açıklamayı göster</summary>
          <p className="mt-2 whitespace-pre-wrap break-words rounded-md border border-cizgi p-3 text-sm">{a.ham_metin}</p>
          {(a.surum_sayisi ?? 0) > 1 && (
            <p className="mt-1 text-xs text-turuncu">
              Satıcı açıklamayı değiştirmiş: {a.surum_sayisi} farklı hali görüldü, burada en sonuncusu var.
            </p>
          )}
        </details>
      )}
      {formAcik && <AnalizFormu ilan={ilan} onBitti={() => setFormAcik(false)} />}
      <p className="mt-3 text-xs text-soluk">
        {a.durum === "tamam" ? `${a.kaynak} · ${tarihSaat(a.zaman)}.` : `Yerel model çalışmadı, yalnızca kural sonucu (${a.hata}).`}
        {" "}Model yanılabilir; satıcıya ve ekspertize mutlaka doğrulatın.
      </p>
    </Bolum>
  );
}
