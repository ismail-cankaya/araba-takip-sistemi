"use client";

import { useState } from "react";
import { VITES_ADLARI, YAKIT_ADLARI } from "@/features/ilanlar";
import { km, tarihSaat, tl } from "@/shared/lib/bicim";
import { Bolum, Button, HataKutusu, Ozellikler, Textarea } from "@/shared/ui";
import { useNotKaydet } from "../hooks";
import { SATICI_ADLARI, type IlanDetay } from "../types";

export function PiyasaDegeri({ ilan }: { ilan: IlanDetay }) {
  const d = ilan.degerleme;
  if (!d) {
    const y = ilan.degerleme_yetersiz;
    return (
      <Bolum baslik="Piyasa değeri">
        <p className="text-soluk">
          Bu model için {y?.orneklem ?? 0} ilan var; tahmin için en az {y?.gereken ?? 30} ilan gerekiyor. Taramalar
          sürdükçe kendiliğinden hesaplanır.
        </p>
      </Bolum>
    );
  }
  const isaret = d.sapma_yuzde > 0 ? "+" : "";
  return (
    <Bolum baslik="Piyasa değeri">
      <Ozellikler satirlar={[
        ["Tahmini adil değer", <b key="a" className="rakam">{tl(d.adil_deger)}</b>],
        ["Olağan aralık", <span key="o" className="rakam">{tl(d.alt)} – {tl(d.ust)}</span>],
        ["Bu ilan", <span key="b" className="rakam">{tl(ilan.son_fiyat)} ({isaret}{d.sapma_yuzde.toLocaleString("tr-TR")}%)</span>],
        ["Karşılaştırılan", `${d.orneklem} ilan (aynı marka ve model, son 60 gün)`],
      ]} />
      {d.uyari && <p className="mt-3 rounded-dugme bg-turuncu-zemin px-3 py-2 text-turuncu">{d.uyari}</p>}
      <p className="mt-3 text-xs text-soluk">
        Tahmin yıl, km ve vitese göre ilan fiyatlarından hesaplanır; paket, hasar ve donanım farkını görmez. İlan fiyatı
        satış fiyatı değildir, gerçek satışlar genelde daha düşüktür.
      </p>
    </Bolum>
  );
}

export function AracBilgileri({ ilan }: { ilan: IlanDetay }) {
  const ad = (sozluk: Record<string, string>, k: string | null) => (k ? sozluk[k] ?? k : "—");
  const satirlar: [string, React.ReactNode][] = [
    ["Marka / model", [ilan.marka, ilan.model, ilan.seri].filter(Boolean).join(" ") || "—"],
    ["Yıl", ilan.yil ?? "—"],
    ["Km", ilan.km != null ? km(ilan.km) : "—"],
    ["Yakıt", ad(YAKIT_ADLARI, ilan.yakit)],
    ["Vites", ad(VITES_ADLARI, ilan.vites)],
    ["Renk", ilan.renk ?? "—"],
    ["Konum", [ilan.il, ilan.ilce].filter(Boolean).join(" / ") || "—"],
    ["Satıcı", ad(SATICI_ADLARI, ilan.satici_tipi)],
    ["İlan no", `${ilan.kaynak} · ${ilan.kaynak_ilan_no}`],
    ["İlan tarihi", ilan.ilan_tarihi ?? "—"],
    ["İlk görülme", `${tarihSaat(ilan.ilk_gorulme)} (${ilan.gun} gün)`],
  ];
  if (ilan.arac_ilan_sayisi > 1) satirlar.push(["Araç ilk görülme", `${ilan.arac_gun} gün önce (önceki ilanlarıyla)`]);
  satirlar.push(["Son görülme", tarihSaat(ilan.son_gorulme)], ["Aramalar", ilan.aramalar.map((a) => a.ad).join(", ") || "—"]);
  return <Bolum baslik="Araç bilgileri"><Ozellikler satirlar={satirlar} /></Bolum>;
}

export function NotBolumu({ ilan }: { ilan: IlanDetay }) {
  const [not, setNot] = useState(ilan.notu ?? "");
  const kaydet = useNotKaydet(ilan.id);
  return (
    <Bolum baslik="Notum">
      <Textarea aria-label="Not" value={not} onChange={(e) => setNot(e.target.value)} placeholder="ör. aradım, tramer 12.000 TL" />
      <div className="mt-2 flex items-center gap-3">
        <Button onClick={() => kaydet.mutate(not)} yukleniyor={kaydet.isPending} disabled={not === (ilan.notu ?? "")}>
          Notu kaydet
        </Button>
        {kaydet.isSuccess && not === (ilan.notu ?? "") && <span className="text-sm text-dusus">Not kaydedildi</span>}
      </div>
      {kaydet.isError && <HataKutusu hata={kaydet.error} className="mt-2" />}
    </Bolum>
  );
}
