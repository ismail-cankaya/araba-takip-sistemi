"use client";

import { EyeOff, Undo2 } from "lucide-react";
import { useState } from "react";
import { Button, IconButton, Sheet } from "@/shared/ui";
import { useIlanGuncelle } from "../hooks";
import { NEDENLER, type IlanOzet } from "../types";

type Props = { ilan: Pick<IlanOzet, "id" | "ilgilenmiyorum" | "model_adi">; metinli?: boolean };

/** "İlgilenmiyorum": neden seçtirir (karar öğrenme için); işaretliyse geri alır. */
export function IlgilenmiyorumMenusu({ ilan, metinli }: Props) {
  const [acik, setAcik] = useState(false);
  const guncelle = useIlanGuncelle();

  if (ilan.ilgilenmiyorum) {
    const geriAl = () => guncelle.mutate({ id: ilan.id, g: { ilgilenmiyorum: false } });
    return metinli
      ? <Button onClick={geriAl}><Undo2 className="size-4" aria-hidden />Geri al</Button>
      : <IconButton etiket="İlgilenmiyorum işaretini geri al" onClick={geriAl}><Undo2 /></IconButton>;
  }

  function sec(neden: string | null) {
    guncelle.mutate({ id: ilan.id, g: neden ? { ilgilenmiyorum: true, ilgilenmeme_nedeni: neden } : { ilgilenmiyorum: true } });
    setAcik(false);
  }

  return (
    <>
      {metinli
        ? <Button onClick={() => setAcik(true)}><EyeOff className="size-4" aria-hidden />İlgilenmiyorum</Button>
        : <IconButton etiket="İlgilenmiyorum" onClick={() => setAcik(true)}><EyeOff /></IconButton>}
      <Sheet acik={acik} onKapat={() => setAcik(false)} baslik="Neden ilgilenmiyorsunuz?">
        <p className="mb-3 text-sm text-soluk">
          {ilan.model_adi ? `${ilan.model_adi} listeden gizlenir. ` : "İlan listeden gizlenir. "}
          Seçtiğiniz neden, benzer ilanları işaretlemek için kullanılır.
        </p>
        <div className="grid grid-cols-2 gap-2">
          {NEDENLER.map(([k, ad]) => (
            <Button key={k} onClick={() => sec(k)} className="justify-start">{ad}</Button>
          ))}
        </div>
        <Button varyant="hayalet" className="mt-2 w-full" onClick={() => sec(null)}>Neden belirtmeden gizle</Button>
      </Sheet>
    </>
  );
}
