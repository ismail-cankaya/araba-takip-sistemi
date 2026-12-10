import { cn } from "@/shared/lib/cn";
import { DURUM_ADI, KAYNAK_ADI, PARCALAR, tramerMetni, type HasarDurumu, type HasarOzeti } from "@/shared/lib/hasar";
import { Bolum } from "@/shared/ui";

const RENK: Record<HasarDurumu, string> = {
  orijinal: "text-dusus", lokal: "text-turuncu", boyali: "text-turuncu", degisen: "text-turuncu",
};

/** İlan detayında 13 parçanın boya/değişen durumu; site ile açıklama birleşik, açıklama esas. */
export function HasarBolumu({ hasar: h, ihlal }: { hasar: HasarOzeti | null; ihlal: string[] }) {
  if (!h) {
    return (
      <Bolum baslik="Boya / değişen">
        <p className="text-soluk">
          Boya/değişen bilgisi henüz yok. Detaylı tarama ya da eklenti ilan sayfasındaki bölümü ve açıklamayı okuyunca
          burada görünür.
        </p>
      </Bolum>
    );
  }
  return (
    <Bolum baslik="Boya / değişen" aciklama={`Kaynak: ${h.kaynaklar.map((k) => KAYNAK_ADI[k] ?? k).join(" + ")}`}>
      <ul className="grid gap-x-6 gap-y-1.5 sm:grid-cols-2">
        {PARCALAR.map(([k, ad]) => {
          const d = h.parcalar[k] as HasarDurumu | undefined;
          return (
            <li key={k} data-parca={k}
                className={cn("flex justify-between gap-3 text-[15px]", ihlal.includes(k) && "font-semibold text-kirmizi")}>
              <span>{ad}</span>
              <span className={cn(!ihlal.includes(k) && (d ? RENK[d] : "text-soluk"))}>{d ? DURUM_ADI[d] : "belirtilmemiş"}</span>
            </li>
          );
        })}
      </ul>
      {(h.diger.length > 0 || h.tramer != null || h.agir_hasar != null) && (
        <ul className="mt-3 flex flex-col gap-1 border-t border-cizgi pt-3 text-[15px]">
          {h.diger.length > 0 && <li>Diğer: {h.diger.join(", ")}</li>}
          {h.tramer != null && (
            <li className={cn(ihlal.includes("tramer") && "font-semibold text-kirmizi")}>
              {h.tramer > 0 ? `Tramer: ${tramerMetni(h.tramer)}` : "Tramer kaydı yok"}
            </li>
          )}
          {h.agir_hasar != null && (
            <li className={cn(h.agir_hasar && "font-semibold text-kirmizi")}>
              {h.agir_hasar ? "Ağır hasar kaydı var" : "Ağır hasar kaydı yok"}
            </li>
          )}
        </ul>
      )}
      {h.cakismalar.length > 0 && (
        <div className="mt-3 rounded-lg bg-turuncu-zemin p-3 text-sm">
          <p className="font-medium text-turuncu">Site ile açıklama farklı; açıklama esas alındı</p>
          <ul className="mt-1 list-disc pl-5">{h.cakismalar.map((c) => <li key={c}>{c}</li>)}</ul>
        </div>
      )}
    </Bolum>
  );
}
