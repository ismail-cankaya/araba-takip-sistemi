"use client";

import { useState } from "react";
import { SITE_ADLARI, type GenelTaramaAyarlari } from "@/features/taramalar";
import { Bolum, Button, Checkbox, Field, HataKutusu, Input, Skeleton } from "@/shared/ui";
import { useTaramaAyarlari, useTaramaAyarlariKaydet } from "../hooks";

function Cift({ etiket, deger, degisti, ipucu }: { etiket: string; deger: [number, number]; degisti: (v: [number, number]) => void; ipucu: string }) {
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium">{etiket}</legend>
      <div className="flex items-center gap-2">
        <Input type="number" min={0} aria-label={`${etiket} en az`} value={deger[0]} onChange={(e) => degisti([Number(e.target.value), deger[1]])} />
        <span className="text-soluk">–</span>
        <Input type="number" min={0} aria-label={`${etiket} en çok`} value={deger[1]} onChange={(e) => degisti([deger[0], Number(e.target.value)])} />
        <span className="text-soluk">sn</span>
      </div>
      <p className="mt-1.5 text-sm text-soluk">{ipucu}</p>
    </fieldset>
  );
}

function Sayi({ etiket, deger, degisti, ipucu, adim = 1 }: { etiket: string; deger: number; degisti: (v: number) => void; ipucu: string; adim?: number }) {
  return (
    <Field etiket={etiket} ipucu={ipucu}>
      {(id) => <Input id={id} type="number" min={0} step={adim} value={deger} onChange={(e) => degisti(Number(e.target.value))} />}
    </Field>
  );
}

function Form({ ilk }: { ilk: GenelTaramaAyarlari }) {
  const [a, setA] = useState(ilk);
  const kaydet = useTaramaAyarlariKaydet();
  const g = (d: Partial<GenelTaramaAyarlari>) => {
    setA((s) => ({ ...s, ...d }));
    if (kaydet.isSuccess) kaydet.reset();  // "Kaydedildi." yalnızca kaydedilen hâli anlatsın
  };
  const sessizKapali = a.sessiz_baslangic === a.sessiz_bitis;
  return (
    <form onSubmit={(e) => { e.preventDefault(); kaydet.mutate(a); }}>
      <Bolum baslik="Otomatik tarama" aciklama="Siteleri yormadan ve engellenmeden taramak için hız ve sınırlar.">
        <div className="mb-4 flex flex-wrap gap-x-6">
          {Object.keys(SITE_ADLARI).map((s) => (
            <Checkbox key={s} etiket={`${SITE_ADLARI[s]} taransın`} checked={a.siteler[s] ?? false}
                      onChange={(e) => g({ siteler: { ...a.siteler, [s]: e.target.checked } })} />
          ))}
        </div>
        <div className="grid gap-5 sm:grid-cols-2">
          <Cift etiket="Sayfalar arası bekleme" deger={a.sayfa_bekleme} degisti={(v) => g({ sayfa_bekleme: v })}
                ipucu="Her seferinde bu aralıkta rastgele beklenir." />
          <Cift etiket="İlan detayları arası bekleme" deger={a.detay_bekleme} degisti={(v) => g({ detay_bekleme: v })}
                ipucu="Detaylı modda iki ilan arasında." />
          <Sayi etiket="Aynı arama için en az aralık (saat)" deger={a.en_az_aralik_saat} adim={0.5} degisti={(v) => g({ en_az_aralik_saat: v })}
                ipucu="Elle taramada uyarı verir, yine de başlatabilirsiniz." />
          <Sayi etiket="Site başına günlük sayfa sınırı" deger={a.gunluk_sayfa} degisti={(v) => g({ gunluk_sayfa: v })}
                ipucu="Dolunca o gün o sitede tarama yapılmaz." />
          <Sayi etiket="Site başına günlük ilan detayı sınırı" deger={a.gunluk_detay} degisti={(v) => g({ gunluk_detay: v })}
                ipucu="Detaylı modda açılan ilan sayısı." />
          <fieldset className="min-w-0">
            <legend className="mb-1.5 text-sm font-medium">Sessiz saatler</legend>
            <div className="flex items-center gap-2">
              <Input type="time" aria-label="Sessiz saat başlangıcı" value={a.sessiz_baslangic} onChange={(e) => g({ sessiz_baslangic: e.target.value })} />
              <span className="text-soluk">–</span>
              <Input type="time" aria-label="Sessiz saat bitişi" value={a.sessiz_bitis} onChange={(e) => g({ sessiz_bitis: e.target.value })} />
            </div>
            <p className="mt-1.5 text-sm text-soluk">
              {sessizKapali ? "Sessiz saatler kapalı: iki saat eşit." : "Bu aralıkta programlı tarama başlamaz (ikisi eşitse kapalı)."}
            </p>
          </fieldset>
          <Sayi etiket="Doğrulama / giriş için bekleme (dk)" deger={a.kullanici_bekleme_dk} degisti={(v) => g({ kullanici_bekleme_dk: v })}
                ipucu="Siz çözmezseniz o site atlanır." />
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <Button type="submit" varyant="birincil" yukleniyor={kaydet.isPending}>Kaydet</Button>
          {kaydet.isSuccess && <span role="status" className="text-sm text-dusus">Kaydedildi.</span>}
        </div>
        {kaydet.isError && <HataKutusu hata={kaydet.error} className="mt-3" />}
      </Bolum>
    </form>
  );
}

export function TaramaAyarFormu() {
  const s = useTaramaAyarlari();
  if (s.isPending) return <Skeleton className="h-80 rounded-kart" />;
  if (s.isError) return <HataKutusu hata={s.error} />;
  return <Form ilk={s.data} />;
}
