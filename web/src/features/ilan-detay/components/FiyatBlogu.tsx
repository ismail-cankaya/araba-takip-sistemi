import { FiyatSatiri } from "@/features/ilanlar";
import { tl } from "@/shared/lib/bicim";
import { PiyasaGostergesi } from "@/shared/ui";
import type { IlanDetay } from "../types";

export function FiyatBlogu({ ilan }: { ilan: IlanDetay }) {
  const d = ilan.degerleme;
  return (
    <div className="flex flex-col gap-3">
      <FiyatSatiri ilan={ilan} buyuk />
      {ilan.ilk_fiyat !== ilan.son_fiyat && !(ilan.dusus_yuzde && ilan.dusus_yuzde > 0) && (
        <p className="text-sm text-soluk">İlk görülen fiyat {tl(ilan.ilk_fiyat)}</p>
      )}
      <PiyasaGostergesi sapma={d?.sapma_yuzde ?? null} adil={d?.adil_deger ?? null}
                        orneklem={ilan.degerleme_yetersiz?.orneklem ?? null} gereken={ilan.degerleme_yetersiz?.gereken}
                        detayEksik={ilan.detay_eksik} />
    </div>
  );
}
