"use client";

import { useState } from "react";
import { ModelSecimi, modelAnahtari, useModeller } from "@/features/piyasa";
import { tl } from "@/shared/lib/bicim";
import { Bolum, Button, Card, EmptyState, Field, HataKutusu, Input, Ozellikler, PiyasaGostergesi, Select, Skeleton } from "@/shared/ui";
import { useSaticiHesapla } from "../hooks";
import type { SaticiSonucu } from "../types";

function Sonuc({ s }: { s: Extract<SaticiSonucu, { yeterli: true }> }) {
  return (
    <Bolum baslik="Sonuç" aciklama={`${s.orneklem} ilandan hesaplandı. İlan fiyatları satış fiyatı değildir; "kalktı" 14 gündür görülmeyen ilan demektir, satıldığı kesin değildir.`}>
      <p className="text-sm text-soluk">Tahmini piyasa değeri</p>
      <p className="rakam font-baslik text-4xl font-bold">{tl(s.adil_deger)}</p>
      <p className="mt-1 text-soluk">Olağan aralık {tl(s.alt)} – {tl(s.ust)}</p>
      {s.fiyat != null && (
        <div className="mt-4">
          <p className="mb-2 text-sm">Sizin fiyatınız: <b className="rakam">{tl(s.fiyat)}</b></p>
          <PiyasaGostergesi sapma={s.sapma_yuzde} adil={s.adil_deger} orneklem={s.orneklem} />
        </div>
      )}
      <Ozellikler className="mt-4" satirlar={[
        ["Tahmini yayında kalma", s.tahmini_gun == null ? "Henüz tahmin yok (yeterince kalkmış ilan birikmedi)"
          : `yaklaşık ${s.tahmini_gun} gün (benzer fiyatlı ${s.gun_orneklem} kalkmış ilana göre)`],
        ["Benzer ilanlar", `Yayında ±1 yıl, ±30.000 km ${s.benzer_aktif} ilan; ${s.daha_ucuz_benzer} tanesi ${s.fiyat ? "sizin fiyatınızdan" : "bu değerden"} ucuz`],
      ]} />
    </Bolum>
  );
}

export function SaticiEkrani() {
  const modeller = useModeller();
  const hesapla = useSaticiHesapla();
  const [model, setModel] = useState("");
  const [yil, setYil] = useState("");
  const [km, setKm] = useState("");
  const [vites, setVites] = useState("duz");
  const [fiyat, setFiyat] = useState("");
  const etkin = model || (modeller.data?.[0] ? modelAnahtari(modeller.data[0]) : "");

  function gonder(e: React.FormEvent) {
    e.preventDefault();
    const [marka_anahtar, model_anahtar] = etkin.split("/");
    hesapla.mutate({ marka_anahtar, model_anahtar, yil: Number(yil), km: Number(km), vites, fiyat: fiyat ? Number(fiyat) : null });
  }

  const s = hesapla.data;
  return (
    <div className="flex flex-col gap-4">
      <div>
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Aracımı satarsam</h1>
        <p className="mt-1 text-soluk">Kendi aracınızın özelliklerini girin; aynı modelin kayıtlı ilanlarıyla karşılaştırılır.</p>
      </div>
      {modeller.isPending ? <Skeleton className="h-48 rounded-kart" /> : modeller.isError ? <HataKutusu hata={modeller.error} /> :
       modeller.data.length === 0 ? <EmptyState baslik="Henüz kayıtlı ilan yok" aciklama="Karşılaştırma için önce aynı modelin ilanları toplanmalı." /> : (
        <Card as="form" onSubmit={gonder} className="grid gap-4 p-4 sm:grid-cols-2 sm:p-5 lg:grid-cols-3">
          <Field etiket="Model" className="sm:col-span-2 lg:col-span-1">
            {(id) => <ModelSecimi id={id} modeller={modeller.data} deger={etkin} degisti={setModel} />}
          </Field>
          <Field etiket="Yıl">{(id) => <Input id={id} type="number" min={1980} max={2100} required value={yil} onChange={(e) => setYil(e.target.value)} />}</Field>
          <Field etiket="Km">{(id) => <Input id={id} type="number" min={0} step={1000} required value={km} onChange={(e) => setKm(e.target.value)} />}</Field>
          <Field etiket="Vites">
            {(id) => (
              <Select id={id} value={vites} onChange={(e) => setVites(e.target.value)}>
                <option value="duz">Düz</option><option value="otomatik">Otomatik</option><option value="yari_otomatik">Yarı otomatik</option>
              </Select>
            )}
          </Field>
          <Field etiket="Düşündüğüm fiyat" ipucu="İsteğe bağlı">
            {(id) => <Input id={id} type="number" min={0} step={1000} value={fiyat} onChange={(e) => setFiyat(e.target.value)} />}
          </Field>
          <div className="flex items-end">
            <Button type="submit" varyant="birincil" className="w-full sm:w-auto" yukleniyor={hesapla.isPending}>Hesapla</Button>
          </div>
        </Card>
      )}
      {hesapla.isError && <HataKutusu hata={hesapla.error} />}
      {s && !s.yeterli && (
        <EmptyState baslik="Yetersiz veri" aciklama={`Bu model için son 60 günde ${s.orneklem} ilan var, en az ${s.gereken} gerekiyor.`} />
      )}
      {s && s.yeterli && <Sonuc s={s} />}
    </div>
  );
}
