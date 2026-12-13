"use client";

import { useState } from "react";
import { SITE_ADLARI, useTaramaAyarlari, type GenelTaramaAyarlari, type TaramaSitesi } from "@/features/taramalar";
import { Button, Field, Input, Select } from "@/shared/ui";
import { bosOzelAyarlar, ozelAyarSayisi, type AramaOzelAyarlari } from "../types";

const SITELER: TaramaSitesi[] = ["arabam", "sahibinden"];

/** İki parçalı alan (aralık, saat çifti): ikisi de doluysa değer, ikisi de boşsa null (genel ayar). */
function CiftAlan<T extends number | string>({ etiket, deger, genel, tur, birim, degisti, ipucu }: {
  etiket: string; deger: [T, T] | null; genel?: [T, T]; tur: "number" | "time"; birim?: string;
  degisti: (v: [T, T] | null) => void; ipucu?: string;
}) {
  const [metin, setMetin] = useState<[string, string]>(deger ? [String(deger[0]), String(deger[1])] : ["", ""]);
  const yarim = (metin[0] === "") !== (metin[1] === "");
  const yaz = (i: 0 | 1, v: string) => {
    const yeni: [string, string] = i === 0 ? [v, metin[1]] : [metin[0], v];
    setMetin(yeni);
    const cevir = (x: string) => (tur === "number" ? Number(x) : x) as T;
    degisti(yeni[0] !== "" && yeni[1] !== "" ? [cevir(yeni[0]), cevir(yeni[1])] : null);
  };
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium">{etiket}</legend>
      <div className="flex items-center gap-2">
        <Input type={tur} min={0} aria-label={`${etiket} en az`} value={metin[0]} placeholder={genel ? String(genel[0]) : undefined}
               onChange={(e) => yaz(0, e.target.value)} />
        <span className="text-soluk">–</span>
        <Input type={tur} min={0} aria-label={`${etiket} en çok`} value={metin[1]} placeholder={genel ? String(genel[1]) : undefined}
               onChange={(e) => yaz(1, e.target.value)} />
        {birim && <span className="text-soluk">{birim}</span>}
      </div>
      <p className={yarim ? "mt-1.5 text-sm text-kirmizi" : "mt-1.5 text-sm text-soluk"}>
        {yarim ? "İkisini de doldurun ya da ikisini de boş bırakın; şu an genel ayar geçerli."
          : deger ? ipucu : `Boş: genel ayar${genel ? ` (${genel[0]} – ${genel[1]}${birim ? ` ${birim}` : ""})` : ""}.`}
      </p>
    </fieldset>
  );
}

function SayiAlan({ etiket, deger, genel, degisti, adim = 1, en_az = 0 }: {
  etiket: string; deger: number | null; genel?: number; degisti: (v: number | null) => void; adim?: number; en_az?: number;
}) {
  return (
    <Field etiket={etiket} ipucu={`Boş: genel ayar${genel !== undefined ? ` (${genel})` : ""}.`}>
      {(id) => (
        <Input id={id} type="number" min={en_az} step={adim} value={deger ?? ""} placeholder={genel !== undefined ? String(genel) : undefined}
               onChange={(e) => degisti(e.target.value === "" ? null : Number(e.target.value))} />
      )}
    </Field>
  );
}

/** Ayarlar'daki otomatik tarama ayarlarının bu aramaya özel hâli; boş bırakılan her alanda genel ayar geçerli. */
export function OzelAyarlar({ o, degisti }: { o: AramaOzelAyarlari; degisti: (o: AramaOzelAyarlari) => void }) {
  const sorgu = useTaramaAyarlari();
  const g: Partial<GenelTaramaAyarlari> = sorgu.data && !Array.isArray(sorgu.data) ? sorgu.data : {};
  const [surum, setSurum] = useState(0);  // "genele dön" deyince çift alanların yerel metni de sıfırlansın
  const d = (k: Partial<AramaOzelAyarlari>) => degisti({ ...o, ...k });
  const sessiz = o.sessiz_baslangic !== null && o.sessiz_bitis !== null ? [o.sessiz_baslangic, o.sessiz_bitis] as [string, string] : null;
  const sayi = ozelAyarSayisi(o);

  return (
    <div className="mt-5 border-t border-cizgi pt-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-medium">Hız ve sınırlar</p>
          <p className="text-sm text-soluk">
            {sayi === 0 ? "Tümü Ayarlar'daki genel değerleri kullanıyor." : `${sayi} ayar bu aramaya özel; boş alanlarda genel ayar geçerli.`}
          </p>
        </div>
        {sayi > 0 && (
          <Button varyant="hayalet" onClick={() => { degisti(bosOzelAyarlar()); setSurum((s) => s + 1); }}>
            Genel ayarlara dön
          </Button>
        )}
      </div>
      <div className="grid gap-5 sm:grid-cols-2">
        {SITELER.map((s) => {
          const ozel = o.siteler[s];
          const genelAcik = g.siteler?.[s];
          return (
            <Field key={s} etiket={`${SITE_ADLARI[s]} taransın mı`}>
              {(id) => (
                <Select id={id} value={ozel === undefined ? "genel" : ozel ? "evet" : "hayir"}
                        onChange={(e) => {
                          const kalan = { ...o.siteler };
                          delete kalan[s];
                          d({ siteler: e.target.value === "genel" ? kalan : { ...kalan, [s]: e.target.value === "evet" } });
                        }}>
                  <option value="genel">Genel ayar{genelAcik === undefined ? "" : genelAcik ? " (taransın)" : " (taranmasın)"}</option>
                  <option value="evet">Taransın</option>
                  <option value="hayir">Taranmasın</option>
                </Select>
              )}
            </Field>
          );
        })}
        <CiftAlan key={`sb${surum}`} etiket="Sayfalar arası bekleme" tur="number" birim="sn" deger={o.sayfa_bekleme} genel={g.sayfa_bekleme}
                  degisti={(v) => d({ sayfa_bekleme: v })} ipucu="Her seferinde bu aralıkta rastgele beklenir." />
        <CiftAlan key={`db${surum}`} etiket="İlan detayları arası bekleme" tur="number" birim="sn" deger={o.detay_bekleme} genel={g.detay_bekleme}
                  degisti={(v) => d({ detay_bekleme: v })} ipucu="Detaylı modda iki ilan arasında." />
        <SayiAlan etiket="Aynı arama için en az aralık (saat)" deger={o.en_az_aralik_saat} genel={g.en_az_aralik_saat} adim={0.5}
                  degisti={(v) => d({ en_az_aralik_saat: v })} />
        <SayiAlan etiket="Site başına günlük sayfa sınırı" deger={o.gunluk_sayfa} genel={g.gunluk_sayfa}
                  degisti={(v) => d({ gunluk_sayfa: v })} />
        <SayiAlan etiket="Site başına günlük ilan detayı sınırı" deger={o.gunluk_detay} genel={g.gunluk_detay}
                  degisti={(v) => d({ gunluk_detay: v })} />
        <CiftAlan key={`ss${surum}`} etiket="Sessiz saatler" tur="time" deger={sessiz}
                  genel={g.sessiz_baslangic && g.sessiz_bitis ? [g.sessiz_baslangic, g.sessiz_bitis] : undefined}
                  degisti={(v) => d({ sessiz_baslangic: v?.[0] ?? null, sessiz_bitis: v?.[1] ?? null })}
                  ipucu={sessiz && sessiz[0] === sessiz[1] ? "Sessiz saatler kapalı: iki saat eşit." : "Bu aralıkta programlı tarama başlamaz."} />
        <SayiAlan etiket="Doğrulama / giriş için bekleme (dk)" deger={o.kullanici_bekleme_dk} genel={g.kullanici_bekleme_dk} en_az={1}
                  degisti={(v) => d({ kullanici_bekleme_dk: v })} />
      </div>
      <p className="mt-3 text-sm text-soluk">
        Günlük sınırlar sitenin o günkü toplam kullanımına göre denetlenir; bu aramanın sınırı yalnız bu aramanın taramalarında geçerlidir.
      </p>
    </div>
  );
}
