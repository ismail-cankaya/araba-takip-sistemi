"use client";

import { CircleAlert, CircleCheck, Info } from "lucide-react";
import { useState } from "react";
import { tarihSaat } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { Bolum, Button, HataKutusu, Textarea } from "@/shared/ui";
import { bulgulariCikar, type Bulgu } from "../bulgular";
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
        <span className="text-sm text-soluk">Yerel modelle okunur, metnin kendisi saklanmaz.</span>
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
      <ul className="flex flex-col gap-2.5">{bulgulariCikar(a.alanlar).map((b) => <Satir key={b.baslik} b={b} />)}</ul>
      {formAcik && <AnalizFormu ilan={ilan} onBitti={() => setFormAcik(false)} />}
      <p className="mt-3 text-xs text-soluk">
        {a.durum === "tamam" ? `${a.kaynak} · ${tarihSaat(a.zaman)}.` : `Yerel model çalışmadı, yalnızca kural sonucu (${a.hata}).`}
        {" "}Model yanılabilir; satıcıya ve ekspertize mutlaka doğrulatın.
      </p>
    </Bolum>
  );
}
