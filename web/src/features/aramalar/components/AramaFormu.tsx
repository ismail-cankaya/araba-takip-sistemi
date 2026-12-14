"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useGecikmeliDeger } from "@/shared/lib/gecikme";
import { Bolum, Button, Checkbox, EmptyState, Field, HataKutusu, Input, Skeleton, Textarea } from "@/shared/ui";
import { useArama, useAramaKaydet, useAramaSil, useMeta, useOnizleme } from "../hooks";
import {
  bosFiltreler, bosOzelAyarlar, DETAY_SECIMLERI, SAYFA_BASINA_ILAN, FILTRE_ADLARI, varsayilanTaramaAyarlari, type Arama, type AramaGirdi, type AramaTaramaAyarlari,
  type Filtreler, type Meta,
} from "../types";
import { alaninBolumu, dogrula, saatleriAyir, sunucuHatalari, type FormBolumu, type Hatalar } from "../dogrulama";
import { aralikOzeti, markaOzeti, ozellikOzeti, taramaOzeti, temelOzeti } from "../ozet";
import { AcilirBolum, AlanHatasi } from "./AcilirBolum";
import { AralikAlanlari, MarkaModelAlanlari, OzellikAlanlari } from "./FiltreBolumu";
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
    <div data-alan="linkler">
      <h3 className="mb-1 font-semibold">Site linkleri</h3>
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
    </div>
  );
}

function TaramaAyarlari({ ta, degistir, hatalar }: {
  ta: AramaTaramaAyarlari; degistir: (d: Partial<AramaTaramaAyarlari>) => void; hatalar: Hatalar;
}) {
  const tavan = ta.azami_sayfa * SAYFA_BASINA_ILAN;
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <div data-alan="azami_sayfa">
        <Field etiket="Site başına en çok sayfa" ipucu={`Bir sayfada ${SAYFA_BASINA_ILAN} ilan.`}>
          {(id) => <Input id={id} type="number" min={1} max={20} value={ta.azami_sayfa}
                          onChange={(e) => {
                            const sayfa = Number(e.target.value);
                            degistir({ azami_sayfa: sayfa, azami_detay: sayfa * SAYFA_BASINA_ILAN });
                          }} />}
        </Field>
        <AlanHatasi mesaj={hatalar.azami_sayfa} />
      </div>
      <div data-alan="azami_detay">
        <Field etiket="Detaylı modda en çok ilan"
               ipucu={`${ta.azami_sayfa} sayfa × ${SAYFA_BASINA_ILAN} ilan = ${tavan}`}>
          {(id) => <Input id={id} type="number" min={0} max={tavan} value={ta.azami_detay}
                          onChange={(e) => degistir({ azami_detay: Math.min(Number(e.target.value), tavan) })} />}
        </Field>
        <AlanHatasi mesaj={hatalar.azami_detay} />
      </div>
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

const BOLUMLER: [FormBolumu, string][] = [
  ["temel", "Temel"], ["marka", "Marka ve model"], ["aralik", "Fiyat, yıl ve km"], ["ozellik", "Özellikler"],
  ["tarama", "Tarama ayarları"],
];

/** İlk hatalı alana kaydırır ve odaklar (bölümü açıldıktan sonra). */
function ilkHatayaGit(form: HTMLFormElement | null) {
  requestAnimationFrame(() => {
    const hata = form?.querySelector<HTMLElement>("[data-hata]");
    const alan = hata?.closest<HTMLElement>("[data-alan]") ?? hata;
    alan?.scrollIntoView?.({ block: "center", behavior: "smooth" });
    alan?.querySelector<HTMLElement>("input, textarea, select, button")?.focus({ preventScroll: true });
  });
}

function FormGovdesi({ id, arama, meta }: { id: number | null; arama?: Arama; meta: Meta }) {
  const router = useRouter();
  const formRef = useRef<HTMLFormElement>(null);
  const [form, setForm] = useState<AramaGirdi>(() => baslangic(arama));
  const [sahibinden, setSahibinden] = useState(arama?.linkler.sahibinden.join("\n") ?? "");
  const [ozel, setOzel] = useState(arama?.linkler.arabam_ozel.join("\n") ?? "");
  const [saatMetni, setSaatMetni] = useState((arama?.saatler ?? ["09:00", "20:00"]).join(", "));
  const [acik, setAcik] = useState<Set<FormBolumu>>(() => new Set(["temel"]));
  const [denendi, setDenendi] = useState(false);
  const [sunucuHata, setSunucuHata] = useState<Hatalar>({});
  const [silOnay, setSilOnay] = useState(false);
  const kaydet = useAramaKaydet(id);
  const sil = useAramaSil();

  const durum = JSON.stringify([form, sahibinden, ozel, saatMetni]);
  const [ilkDurum] = useState(durum);
  const degisti = durum !== ilkDurum && !kaydet.isSuccess;
  useEffect(() => {
    if (!degisti) return;
    const uyar = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = ""; };
    window.addEventListener("beforeunload", uyar);
    return () => window.removeEventListener("beforeunload", uyar);
  }, [degisti]);

  const degistir = (d: Partial<AramaGirdi>) => setForm((s) => ({ ...s, ...d }));
  const fDegistir = (d: Partial<Filtreler>) => setForm((s) => ({ ...s, filtreler: { ...s.filtreler, ...d } }));
  const ta = form.tarama_ayarlari;
  // ilk denemeden sonra istemci kuralları her değişiklikte yeniden denetlenir; sunucu hataları sonraki kayda dek kalır
  const hatalar: Hatalar = { ...sunucuHata, ...(denendi ? dogrula(form, saatMetni) : {}) };
  const hataliBolumler = new Set(Object.keys(hatalar).map(alaninBolumu));
  const ac = (b: FormBolumu) => setAcik((s) => {
    const y = new Set(s);
    if (y.has(b)) y.delete(b); else y.add(b);
    return y;
  });
  const hatalariGoster = (h: Hatalar) => {
    setAcik((s) => new Set([...s, ...Object.keys(h).map(alaninBolumu)]));
    ilkHatayaGit(formRef.current);
  };

  function gonder(e: React.FormEvent) {
    e.preventDefault();
    setDenendi(true);
    setSunucuHata({});
    const h = dogrula(form, saatMetni);
    if (Object.keys(h).length) return hatalariGoster(h);
    const govde: AramaGirdi = {
      ...form,
      linkler: { sahibinden: satirlar(sahibinden), arabam_ozel: satirlar(ozel) },
      saatler: saatleriAyir(saatMetni),
    };
    kaydet.mutate(govde, {
      onSuccess: () => router.push("/aramalar"),
      onError: (hata) => {
        const sh = sunucuHatalari(hata);
        if (sh) { setSunucuHata(sh); hatalariGoster(sh); }
      },
    });
  }

  const ozetler: Record<FormBolumu, string> = {
    temel: temelOzeti(form), marka: markaOzeti(form, meta), aralik: aralikOzeti(form),
    ozellik: ozellikOzeti(form, meta), tarama: taramaOzeti(form, saatMetni),
  };
  const govdeler: Record<FormBolumu, React.ReactNode> = {
    temel: (
      <div className="flex flex-col gap-4">
        <div data-alan="ad">
          <Field etiket="Ad">
            {(fid) => <Input id={fid} value={form.ad} placeholder="ör. LPG 500 bin altı" aria-invalid={!!hatalar.ad}
                             onChange={(e) => degistir({ ad: e.target.value })} />}
          </Field>
          <AlanHatasi mesaj={hatalar.ad} />
        </div>
        <SerbestMetin onCevrildi={(s, cumle) => setForm((f) => ({ ...f, ad: f.ad || cumle.slice(0, 60), filtreler: { ...bosFiltreler(), ...s.filtreler } }))} />
        <div>
          <Checkbox etiket="Aktif" checked={form.aktif} onChange={(e) => degistir({ aktif: e.target.checked })} />
          <Checkbox etiket="Bildirim gönder (telefon / Telegram)" checked={form.bildirim} onChange={(e) => degistir({ bildirim: e.target.checked })} />
        </div>
      </div>
    ),
    marka: <MarkaModelAlanlari f={form.filtreler} degistir={fDegistir} meta={meta} />,
    aralik: <AralikAlanlari f={form.filtreler} degistir={fDegistir} hatalar={hatalar} />,
    ozellik: <OzellikAlanlari f={form.filtreler} degistir={fDegistir} meta={meta} />,
    tarama: (
      <div className="flex flex-col gap-6">
        <div data-alan="program">
          <h3 className="mb-1 font-semibold">Otomatik tarama</h3>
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
          <AlanHatasi mesaj={hatalar.program} />
          {!form.otomatik && (
            <div data-alan="saatler" className="mt-2 max-w-sm">
              <Field etiket="Hatırlatma saatleri" ipucu="Virgülle ayırın, ör. 09:00, 20:00">
                {(fid) => <Input id={fid} value={saatMetni} onChange={(e) => setSaatMetni(e.target.value)} placeholder="09:00, 20:00"
                                 aria-invalid={!!hatalar.saatler} />}
              </Field>
              <AlanHatasi mesaj={hatalar.saatler} />
            </div>
          )}
        </div>
        <div>
          <h3 className="mb-1 font-semibold">Sayfa ve detay sınırları</h3>
          <p className="mb-3 text-sm text-soluk">Bu aramanın otomatik ve elle başlatılan taramalarında geçerli.</p>
          <TaramaAyarlari ta={ta} degistir={(d) => degistir({ tarama_ayarlari: { ...ta, ...d } })} hatalar={hatalar} />
        </div>
        <div data-alan="ozel">
          <OzelAyarlar o={ta.ozel} degisti={(ozel) => degistir({ tarama_ayarlari: { ...ta, ozel } })} />
          <AlanHatasi mesaj={hatalar.ozel} />
        </div>
        <SiteLinkleri filtreler={form.filtreler} ozel={ozel} setOzel={setOzel} sahibinden={sahibinden} setSahibinden={setSahibinden} />
        <AlanHatasi mesaj={hatalar.linkler} />
      </div>
    ),
  };
  const hataSayisi = Object.keys(hatalar).length;
  const bilinmeyen = Object.entries(hatalar).filter(([k]) => !BILINEN_ALANLAR.has(k));

  return (
    <form ref={formRef} onSubmit={gonder} noValidate className="flex flex-col gap-3">
      <h1 className="font-baslik text-3xl font-bold tracking-tight">{id ? "Aramayı düzenle" : "Yeni arama"}</h1>
      {BOLUMLER.map(([b, baslik]) => (
        <AcilirBolum key={b} baslik={baslik} ozet={ozetler[b]} acik={acik.has(b)} degistir={() => ac(b)}
                     hatali={hataliBolumler.has(b)}>
          {govdeler[b]}
          {b === "tarama" && bilinmeyen.map(([k, m]) => <AlanHatasi key={k} mesaj={`${k.replaceAll("_", " ")}: ${m}`} />)}
        </AcilirBolum>
      ))}
      {id && (
        <Bolum baslik="Aramayı sil" aciklama="Arama ve kayıt geçmişi silinir; ilanlar kalır." className="mt-3">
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
      {kaydet.isError && !sunucuHatalari(kaydet.error) && <HataKutusu hata={kaydet.error} />}
      <div className="sticky bottom-[calc(57px+env(safe-area-inset-bottom))] z-30 mt-2 rounded-kart border border-cizgi bg-kart/95
                      px-4 py-2 shadow-kart backdrop-blur lg:bottom-3">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <p role="status" className="min-w-0 flex-1 text-sm">
            {hataSayisi > 0 ? <span className="text-kirmizi">{hataSayisi} alanda düzeltme gerekiyor</span>
              : degisti ? <span className="inline-flex items-center gap-1.5 text-turuncu">
                  <span aria-hidden className="size-2 rounded-full bg-turuncu" />Kaydedilmemiş değişiklikler</span>
              : <span className="text-soluk">{id ? "Değişiklik yok" : "Yeni arama"}</span>}
          </p>
          <div className="flex gap-2">
            <Button varyant="hayalet" onClick={() => {
              if (!degisti || window.confirm("Kaydedilmemiş değişiklikler silinsin mi?")) router.push("/aramalar");
            }}>Vazgeç</Button>
            <Button type="submit" varyant="birincil" yukleniyor={kaydet.isPending}>Kaydet</Button>
          </div>
        </div>
      </div>
    </form>
  );
}

const BILINEN_ALANLAR = new Set(["ad", "yil", "km", "fiyat", "saatler", "program", "azami_sayfa", "azami_detay", "ozel", "linkler"]);

export function AramaFormu({ id }: { id?: number }) {
  const meta = useMeta();
  const arama = useArama(id ?? null);
  if (meta.isError) return <HataKutusu hata={meta.error} />;
  if (arama.isError) return <EmptyState baslik="Arama bulunamadı" aciklama={arama.error.message} />;
  if (meta.isPending || (id != null && arama.isPending)) return <Skeleton className="h-96 rounded-kart" />;
  return <FormGovdesi id={id ?? null} arama={arama.data} meta={meta.data} />;
}
