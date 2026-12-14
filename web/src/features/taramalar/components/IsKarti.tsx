"use client";

import { ExternalLink, TriangleAlert } from "lucide-react";
import { sayi, tarihSaat } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { Badge, Button, Card, dugmeSinifi, HataKutusu, Progress } from "@/shared/ui";
import { useIsIslemi } from "../hooks";
import { DURUM_ADLARI, ilerlemeOrani, MOD_ADLARI, SITE_ADLARI, TETIK_ADLARI, type TaramaIsi } from "../types";
import { CanliGorunumBaglantisi } from "./CanliGorunumBaglantisi";

/** "3 sayfa · 150 ilan · 7 yeni · 2 fiyat değişen" (detaylıda açıklama sayısı da). */
export function sayacMetni(i: TaramaIsi): string {
  if (i.mod === "giris") return "—";
  const p = [`${i.sayfa_sayisi} sayfa`, `${sayi(i.ilan_okunan)} ilan`, `${i.yeni} yeni`, `${i.fiyat_degisen} fiyat değişen`];
  if (i.mod === "detayli") p.push(`${i.analiz_edilen}/${i.detay_acilan} açıklama`);
  return p.join(" · ");
}

export const isBasligi = (i: TaramaIsi) =>
  `${i.arama_adi ?? "sahibinden girişi"} · ${SITE_ADLARI[i.site]} · ${MOD_ADLARI[i.mod]}`;

/** Çalışan ya da sıradaki bir tarama işi. */
export function IsKarti({ is: i }: { is: TaramaIsi }) {
  const islem = useIsIslemi();
  const bekliyor = i.durum === "kullanici_bekleniyor";
  const oran = ilerlemeOrani(i.ilerleme);
  return (
    <Card as="article" className={cn("flex flex-col gap-3 p-4", bekliyor && "border-turuncu", i.durum === "calisiyor" && "border-plaka")}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="font-baslik text-lg leading-tight font-semibold">{isBasligi(i)}</h3>
        <Badge ton={bekliyor ? "dikkat" : i.durum === "calisiyor" ? "yeni" : "notr"}>{DURUM_ADLARI[i.durum]}</Badge>
      </div>
      <p className="text-sm text-soluk">{TETIK_ADLARI[i.tetikleyen]} · {tarihSaat(i.planlanan)}</p>
      {i.durum === "calisiyor" && (
        <div className="flex flex-col gap-2">
          <p className="text-sm">{i.ilerleme ?? "Başlıyor"} · {sayacMetni(i)}</p>
          {oran != null && <Progress oran={oran} etiket="Tarama ilerlemesi" />}
        </div>
      )}
      {bekliyor && (
        <div className="flex gap-2.5 rounded-dugme bg-turuncu-zemin p-3 text-sm">
          <TriangleAlert className="mt-0.5 size-4 shrink-0 text-turuncu" aria-hidden />
          <div>
            <p className="font-semibold">{i.sebep}</p>
            <p>Canlı görünümü açın, sayfadaki doğrulamayı ya da girişi kendiniz tamamlayın, sonra Devam&apos;a basın.</p>
          </div>
        </div>
      )}
      <div className="flex flex-wrap gap-2">
        {bekliyor && (
          <>
            <CanliGorunumBaglantisi className={dugmeSinifi("birincil")}>
              Canlı görünümü aç<ExternalLink className="size-4" aria-hidden />
            </CanliGorunumBaglantisi>
            <Button disabled={i.devam_istendi || islem.isPending} onClick={() => islem.mutate({ id: i.id, ad: "devam" })}>Devam</Button>
          </>
        )}
        {i.durum === "calisiyor" && (
          <CanliGorunumBaglantisi className={dugmeSinifi("ikincil")}>
            Canlı izle<ExternalLink className="size-4" aria-hidden />
          </CanliGorunumBaglantisi>
        )}
        <Button varyant="tehlike" disabled={i.iptal_istendi || islem.isPending} onClick={() => islem.mutate({ id: i.id, ad: "iptal" })}>
          {i.iptal_istendi ? "İptal ediliyor" : "İptal"}
        </Button>
      </div>
      {islem.isError && <HataKutusu hata={islem.error} />}
    </Card>
  );
}
