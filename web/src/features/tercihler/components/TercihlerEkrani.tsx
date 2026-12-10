"use client";

import { useState } from "react";
import { sayi } from "@/shared/lib/bicim";
import { Bolum, Button, HataKutusu, Ozellikler, Skeleton } from "@/shared/ui";
import { useTercihler, useTercihleriSifirla } from "../hooks";
import { SATICI_ADLARI, type Tercihler } from "../types";

function kuralSatirlari(k: Tercihler["kurallar"]): [string, string][] {
  const s: [string, string][] = [];
  if (k.renkler.length) s.push(["Renk", `${k.renkler.join(", ")} istemiyorsunuz`]);
  if (k.iller.length) s.push(["Konum", `${k.iller.join(", ")} istemiyorsunuz`]);
  if (k.satici_tipleri.length) s.push(["Satıcı", `${k.satici_tipleri.map((x) => SATICI_ADLARI[x] ?? x).join(", ")} istemiyorsunuz`]);
  if (k.km_ust != null) s.push(["Km", `${sayi(k.km_ust)} km ve üstü fazla`]);
  if (k.sapma_ust != null) s.push(["Fiyat", `piyasanın %${k.sapma_ust.toLocaleString("tr-TR")} ve daha üstü pahalı`]);
  if (k.hasarli) s.push(["Hasar", "hasar/tramer kaydı olanları istemiyorsunuz"]);
  return s;
}

function Kurallar({ t }: { t: Tercihler }) {
  const sifirla = useTercihleriSifirla();
  const [onay, setOnay] = useState(false);
  const satirlar = kuralSatirlari(t.kurallar);
  return (
    <Bolum baslik="Öğrenilen kurallar">
      {satirlar.length ? <Ozellikler satirlar={satirlar} /> : (
        <p className="text-soluk">Henüz kural yok. Bir ilana aynı nedenle en az 2 kez &quot;İlgilenmiyorum&quot; deyince burada görünür.</p>
      )}
      {Object.keys(t.nedenler).length > 0 && (
        <p className="mt-3 text-sm text-soluk">Verdiğiniz nedenler: {Object.entries(t.nedenler).map(([a, n]) => `${a} (${n})`).join(", ")}</p>
      )}
      {satirlar.length > 0 && (
        <div className="mt-4">
          {onay ? (
            <div className="flex flex-col gap-2">
              <p className="text-sm">Öğrenilen kurallar silinsin mi? İlgilenmiyorum işaretleri kalır.</p>
              <div className="flex flex-wrap gap-2">
                <Button varyant="tehlike" yukleniyor={sifirla.isPending}
                        onClick={() => sifirla.mutate(undefined, { onSuccess: () => setOnay(false) })}>Evet, sıfırla</Button>
                <Button varyant="hayalet" onClick={() => setOnay(false)}>Vazgeç</Button>
              </div>
            </div>
          ) : <Button onClick={() => setOnay(true)}>Kuralları sıfırla</Button>}
          {sifirla.isError && <HataKutusu hata={sifirla.error} className="mt-2" />}
        </div>
      )}
    </Bolum>
  );
}

export function TercihlerEkrani() {
  const s = useTercihler();
  return (
    <div className="flex flex-col gap-4">
      <div>
        <h1 className="font-baslik text-3xl font-bold tracking-tight">Tercihler</h1>
        <p className="mt-1 max-w-3xl text-soluk">
          Bir ilana &quot;İlgilenmiyorum&quot; derken neden seçerseniz sistem bundan kural çıkarır (aynı nedenle en az 2 kez). Kurala uymayan yeni
          ilanlar bildirimde tek tek yazılmaz, listede &quot;tercihinize uymuyor&quot; diye işaretlenir.
        </p>
      </div>
      {s.isPending ? <Skeleton className="h-48 rounded-kart" /> : s.isError ? <HataKutusu hata={s.error} /> : (
        <>
          <Kurallar t={s.data} />
          <Bolum baslik="Kişisel uygunluk puanı">
            <p>
              {s.data.takip_sayisi} takip edilen, {s.data.red_sayisi} reddedilen ilan.{" "}
              {s.data.puan_hazir ? "İlan listesinde \"Bana uygun\" sıralaması ve uygunluk puanı açık."
                : `Puan için en az ${s.data.gereken} takip edilen ve ${s.data.gereken} reddedilen ilan gerekiyor.`}
            </p>
          </Bolum>
        </>
      )}
    </div>
  );
}
