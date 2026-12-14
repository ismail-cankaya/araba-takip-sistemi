"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useGecikmeliDeger } from "@/shared/lib/gecikme";
import { Bolum, Button, Card, Checkbox, EmptyState, Field, HataKutusu, Input, Skeleton, Textarea } from "@/shared/ui";
import { useArama, useAramaKaydet, useAramaSil, useMeta, useOnizleme } from "../hooks";
import {
  bosFiltreler, bosOzelAyarlar, DETAY_SECIMLERI, SAYFA_BASINA_ILAN, FILTRE_ADLARI, varsayilanTaramaAyarlari, type Arama, type AramaGirdi, type AramaTaramaAyarlari,
  type Filtreler, type Meta,
} from "../types";
import { FiltreBolumu } from "./FiltreBolumu";
import { OzelAyarlar } from "./OzelAyarlar";
import { ProgramDuzenleyici } from "./ProgramDuzenleyici";
import { SerbestMetin } from "./SerbestMetin";

const satirlar = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);

function baslangic(a?: Arama): AramaGirdi {
  if (!a) {
    return { ad: "", filtreler: bosFiltreler(), linkler: { arabam_ozel: [], sahibinden: [] }, saatler: ["09:00", "20:00"],
             bildirim: true, aktif: true, otomatik: false, program: [], tarama_ayarlari: varsayilanTaramaAyarlari() };
  }
  return { ad: a.ad, filtreler: { ...bosFiltreler(), ...a.filtreler }, linkler: a.linkler, saatler: a.saatler, bildirim: a.bildirim,
           aktif: a.aktif, otomatik: a.otomatik, program: a.program,
           tarama_ayarlari: { ...varsayilanTaramaAyarlari(), ...a.tarama_ayarlari,
                              ozel: { ...bosOzelAyarlar(), ...a.tarama_ayarlari?.ozel } } };
}

function SiteLinkleri({ filtreler, ozel, setOzel, sahibinden, setSahibinden }: {
  filtreler: Filtreler; ozel: string; setOzel: (s: string) => void; sahibinden: string; setSahibinden: (s: string) => void;
}) {
  const onizleme = useOnizleme(useGecikmeliDeger(filtreler, 300));
  return (
    <Bolum baslik="Site linkleri">
      <p className="text-sm font-medium">arabam.com (filtrelerden üretilen)</p>
      <ul className="mt-1 flex flex-col gap-1 text-sm break-all">
        {(onizleme.data?.arabam_linkleri ?? []).map((l) => (
          <li key={l}><a href={l} target="_blank" rel="noreferrer" className="text-plaka hover:underline">{l}</a></li>
        ))}
      </ul>
      {onizleme.data && onizleme.data.yerel_filtreler.length > 0 && (
        <p className="mt-2 text-sm text-soluk">
          Linke eklenemeyen filtreler: {onizleme.data.yerel_filtreler.map((x) => FILTRE_ADLARI[x] ?? x).join(", ")}. Sitede bu filtre
          uygulanmaz; bulunan ilanlar sistemde ayrıca süzülür.
        </p>
      )}
      <div className="mt-4 flex flex-col gap-4">
        <Field etiket="arabam.com özel link" ipucu="İsteğe bağlı, satır başına bir link; doluysa üretilen yerine kullanılır.">
          {(id) => <Textarea id={id} value={ozel} onChange={(e) => setOzel(e.target.value)} />}
        </Field>
        <Field etiket="sahibinden.com linkleri" ipucu="Sitede filtreleyip adres çubuğundan kopyalayın; satır başına bir link.">
          {(id) => <Textarea id={id} value={sahibinden} onChange={(e) => setSahibinden(e.target.value)} />}
        </Field>
      </div>
    </Bolum>
  );
}

function TaramaAyarlari({ ta, degistir }: { ta: AramaTaramaAyarlari; degistir: (d: Partial<AramaTaramaAyarlari>) => void }) {
  const tavan = ta.azami_sayfa * SAYFA_BASINA_ILAN;
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Field etiket="Site başına en çok sayfa" ipucu={`Bir sayfada ${SAYFA_BASINA_ILAN} ilan.`}>
        {(id) => <Input id={id} type="number" min={1} max={20} value={ta.azami_sayfa}
                        onChange={(e) => {
                          const sayfa = Number(e.target.value);
                          degistir({ azami_sayfa: sayfa, azami_detay: sayfa * SAYFA_BASINA_ILAN });
                        }} />}
      </Field>
      <Field etiket="Detaylı modda en çok ilan"
             ipucu={`${ta.azami_sayfa} sayfa × ${SAYFA_BASINA_ILAN} ilan = ${tavan}`}>
        {(id) => <Input id={id} type="number" min={0} max={tavan} value={ta.azami_detay}
                        onChange={(e) => degistir({ azami_detay: Math.min(Number(e.target.value), tavan) })} />}
      </Field>
      <fieldset>
        <legend className="mb-1 text-sm font-medium">Detaylı modda hangi ilanlara girilsin</legend>
        {DETAY_SECIMLERI.map(([k, ad]) => (
          <Checkbox key={k} etiket={ad} checked={ta.detay_secimi.includes(k)}
                    onChange={(e) => degistir({ detay_secimi: e.target.checked ? [...ta.detay_secimi, k] : ta.detay_secimi.filter((x) => x !== k) })} />
        ))}
      </fieldset>
      <fieldset>
        <legend className="mb-1 text-sm font-medium">Erken dur</legend>
        <Checkbox etiket="Bir sayfada yeni ya da fiyatı değişen ilan yoksa sonraki sayfalara geçme" checked={ta.erken_dur}
                  onChange={(e) => degistir({ erken_dur: e.target.checked })} />
      </fieldset>
    </div>
  );
}

function FormGovdesi({ id, arama, meta }: { id: number | null; arama?: Arama; meta: Meta }) {
  const router = useRouter();
  const [form, setForm] = useState<AramaGirdi>(() => baslangic(arama));
  const [sahibinden, setSahibinden] = useState(arama?.linkler.sahibinden.join("\n") ?? "");
  const [ozel, setOzel] = useState(arama?.linkler.arabam_ozel.join("\n") ?? "");
  const [saatMetni, setSaatMetni] = useState((arama?.saatler ?? ["09:00", "20:00"]).join(", "));
  const [silOnay, setSilOnay] = useState(false);
  const kaydet = useAramaKaydet(id);
  const sil = useAramaSil();

  const degistir = (d: Partial<AramaGirdi>) => setForm((s) => ({ ...s, ...d }));
  const fDegistir = (d: Partial<Filtreler>) => setForm((s) => ({ ...s, filtreler: { ...s.filtreler, ...d } }));
  const ta = form.tarama_ayarlari;

  function gonder(e: React.FormEvent) {
    e.preventDefault();
    const govde: AramaGirdi = {
      ...form,
      linkler: { sahibinden: satirlar(sahibinden), arabam_ozel: satirlar(ozel) },
      saatler: saatMetni.split(/[,\s]+/).map((s) => s.trim()).filter(Boolean),
    };
    kaydet.mutate(govde, { onSuccess: () => router.push("/aramalar") });
  }

  return (
    <form onSubmit={gonder} className="flex flex-col gap-4 pb-24 lg:pb-0">
      <h1 className="font-baslik text-3xl font-bold tracking-tight">{id ? "Aramayı düzenle" : "Yeni arama"}</h1>
      <SerbestMetin onCevrildi={(s, cumle) => setForm((f) => ({ ...f, ad: f.ad || cumle.slice(0, 60), filtreler: { ...bosFiltreler(), ...s.filtreler } }))} />
      <Card className="p-4 sm:p-5">
        <Field etiket="Ad">
          {(fid) => <Input id={fid} required value={form.ad} placeholder="ör. LPG 500 bin altı" onChange={(e) => degistir({ ad: e.target.value })} />}
        </Field>
      </Card>
      <FiltreBolumu f={form.filtreler} degistir={fDegistir} meta={meta} />
      <SiteLinkleri filtreler={form.filtreler} ozel={ozel} setOzel={setOzel} sahibinden={sahibinden} setSahibinden={setSahibinden} />
      <Bolum baslik="Otomatik tarama">
        <Checkbox etiket="Bu aramayı programa göre otomatik tara (siteye girmeniz gerekmez)" checked={form.otomatik}
                  onChange={(e) => degistir({ otomatik: e.target.checked })} />
        {form.otomatik && (
          <div className="mt-3">
            <ProgramDuzenleyici satirlar={form.program} degisti={(program) => degistir({ program })} />
            <p className="mt-3 text-sm text-soluk">
              Otomatik tarama açıkken hatırlatma gönderilmez; her taramadan sonra özet gelir.
            </p>
          </div>
        )}
      </Bolum>
      <Bolum baslik="Tarama ayarları" aciklama="Bu aramanın otomatik ve elle başlatılan taramalarında geçerli.">
        <TaramaAyarlari ta={ta} degistir={(d) => degistir({ tarama_ayarlari: { ...ta, ...d } })} />
        <OzelAyarlar o={ta.ozel} degisti={(ozel) => degistir({ tarama_ayarlari: { ...ta, ozel } })} />
      </Bolum>
      <Bolum baslik="Bildirim">
        {!form.otomatik && (
          <Field etiket="Hatırlatma saatleri" ipucu="Virgülle ayırın, ör. 09:00, 20:00" className="mb-2 max-w-sm">
            {(fid) => <Input id={fid} value={saatMetni} onChange={(e) => setSaatMetni(e.target.value)} placeholder="09:00, 20:00" />}
          </Field>
        )}
        <Checkbox etiket="Bildirim gönder (telefon / Telegram)" checked={form.bildirim} onChange={(e) => degistir({ bildirim: e.target.checked })} />
        <Checkbox etiket="Aktif" checked={form.aktif} onChange={(e) => degistir({ aktif: e.target.checked })} />
      </Bolum>
      {id && (
        <Bolum baslik="Aramayı sil" aciklama="Arama ve kayıt geçmişi silinir; ilanlar kalır.">
          {silOnay ? (
            <div className="flex flex-wrap gap-2">
              <Button varyant="tehlike" yukleniyor={sil.isPending}
                      onClick={() => sil.mutate(id, { onSuccess: () => router.push("/aramalar") })}>Evet, sil</Button>
              <Button varyant="hayalet" onClick={() => setSilOnay(false)}>Vazgeç</Button>
            </div>
          ) : <Button varyant="tehlike" onClick={() => setSilOnay(true)}>Aramayı sil</Button>}
          {sil.isError && <HataKutusu hata={sil.error} className="mt-2" />}
        </Bolum>
      )}
      {kaydet.isError && <HataKutusu hata={kaydet.error} />}
      <div className="fixed inset-x-0 bottom-[calc(57px+env(safe-area-inset-bottom))] z-30 border-t border-cizgi bg-kart/95 px-4 py-2
                      backdrop-blur lg:static lg:border-0 lg:bg-transparent lg:p-0 lg:backdrop-blur-none">
        <div className="mx-auto flex max-w-xl gap-2 lg:mx-0">
          <Button type="submit" varyant="birincil" className="flex-1 lg:flex-none" yukleniyor={kaydet.isPending}>Kaydet</Button>
          <Button varyant="hayalet" onClick={() => router.push("/aramalar")}>Vazgeç</Button>
        </div>
      </div>
    </form>
  );
}

export function AramaFormu({ id }: { id?: number }) {
  const meta = useMeta();
  const arama = useArama(id ?? null);
  if (meta.isError) return <HataKutusu hata={meta.error} />;
  if (arama.isError) return <EmptyState baslik="Arama bulunamadı" aciklama={arama.error.message} />;
  if (meta.isPending || (id != null && arama.isPending)) return <Skeleton className="h-96 rounded-kart" />;
  return <FormGovdesi id={id ?? null} arama={arama.data} meta={meta.data} />;
}
