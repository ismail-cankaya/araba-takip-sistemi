"use client";

import { tarihSaat, tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { DURUM_ADI, PARCALAR } from "@/shared/lib/hasar";
import { Badge, Bolum, Button, HataKutusu } from "@/shared/ui";
import { useFotografAnalizi } from "../hooks";
import type { BelgeOkumasi, EkspertizOkumasi, IlanDetay, TramerOkumasi } from "../types";

const SINIF_ADI: Record<string, string> = {
  dis: "dış", ic: "iç", motor_bagaj: "motor/bagaj", ekspertiz_raporu: "ekspertiz raporu",
  tramer_ekrani: "tramer ekranı", diger_belge: "diğer belge", diger: "diğer",
};

const tarih = (t: string | null) => (t ? t.split("-").reverse().join(".") : "tarih okunamadı");

function FotoBaglantisi({ b }: { b: BelgeOkumasi<unknown> }) {
  return (
    <a href={b.url} target="_blank" rel="noreferrer" className="text-sm text-soluk underline underline-offset-2">
      {b.sira + 1}. fotoğraf{!b.aktif && " (ilandan kaldırılmış)"}
    </a>
  );
}

function Ekspertiz({ b }: { b: BelgeOkumasi<EkspertizOkumasi> }) {
  const p = b.okuma?.parcalar ?? {};
  const hasarli = PARCALAR.filter(([k]) => p[k] && p[k] !== "orijinal");
  return (
    <div className="flex flex-col gap-1">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">Ekspertiz raporu</span>
        <FotoBaglantisi b={b} />
      </div>
      {!b.okuma?.okunabilir ? (
        <p className="text-sm text-soluk">Rapor okunamadı; fotoğrafa kendiniz bakın.</p>
      ) : hasarli.length === 0 ? (
        <p className="text-sm text-dusus">Okunan parçaların hepsi orijinal.</p>
      ) : (
        <ul className="flex flex-wrap gap-1.5">
          {hasarli.map(([k, ad]) => (
            <li key={k}><Badge ton={p[k] === "degisen" ? "dikkat" : "notr"}>{ad}: {DURUM_ADI[p[k]!]}</Badge></li>
          ))}
        </ul>
      )}
      {b.okuma?.okunabilir && Object.keys(p).length < PARCALAR.length && (
        <p className="text-xs text-soluk">{PARCALAR.length - Object.keys(p).length} parça okunamadı.</p>
      )}
    </div>
  );
}

function Tramer({ b }: { b: BelgeOkumasi<TramerOkumasi> }) {
  const o = b.okuma;
  return (
    <div className="flex flex-col gap-1">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">Tramer ekranı</span>
        <FotoBaglantisi b={b} />
      </div>
      {!o?.okunabilir ? (
        <p className="text-sm text-soluk">Ekran okunamadı; fotoğrafa kendiniz bakın.</p>
      ) : o.hasar_kaydi_yok ? (
        <p className="text-sm text-dusus">Hasar kaydı yok.</p>
      ) : (
        <>
          <ul className="text-sm">
            {o.kayitlar.map((k, i) => <li key={i}>{tarih(k.tarih)}: {tl(k.tutar)}</li>)}
          </ul>
          <p className="text-sm font-medium">Toplam {tl(o.toplam)}</p>
        </>
      )}
    </div>
  );
}

export function FotografAnalizi({ ilan }: { ilan: IlanDetay }) {
  const analiz = useFotografAnalizi(ilan.id);
  const f = ilan.fotograflar;
  if (!f) {
    return (
      <Bolum baslik="Fotoğraflardan okunanlar">
        <p className="text-soluk">
          Fotoğraf listesi yok. İlanın detayı tarandığında fotoğraflar listelenir; ekspertiz raporu ve tramer ekranı
          bu bilgisayardaki görsel modelle okunur.
        </p>
      </Bolum>
    );
  }
  const kalan = f.toplam - f.analiz_edilen;
  const siniflar = Object.entries(f.siniflar).sort((x, y) => y[1] - x[1]);
  const belgeYok = f.analiz_edilen > 0 && f.ekspertiz.length === 0 && f.tramer.length === 0;
  return (
    <Bolum baslik="Fotoğraflardan okunanlar"
           eylem={kalan > 0 && (
             <Button varyant="hayalet" yukleniyor={analiz.isPending || f.calisiyor} onClick={() => analiz.mutate()}>
               {f.analiz_edilen === 0 ? "Fotoğrafları analiz et" : "Kalanları analiz et"}
             </Button>
           )}>
      {f.calisiyor && (
        <p className="mb-3 text-sm text-soluk" role="status">
          Analiz sürüyor: {f.analiz_edilen}/{f.toplam} fotoğraf. Fotoğraf başına birkaç saniye sürer.
        </p>
      )}
      {analiz.isError && <HataKutusu hata={analiz.error} />}
      <div className="flex flex-col gap-4">
        {f.ekspertiz.map((b) => <Ekspertiz key={b.url} b={b} />)}
        {f.tramer.map((b) => <Tramer key={b.url} b={b} />)}
        {belgeYok && <p className="text-soluk">Fotoğraflarda ekspertiz raporu ya da tramer ekranı bulunmadı.</p>}
        {f.analiz_edilen === 0 && !f.calisiyor && (
          <p className="text-soluk">{f.toplam} fotoğraf henüz analiz edilmedi.</p>
        )}
      </div>
      {siniflar.length > 0 && (
        <p className={cn("mt-3 text-xs text-soluk")}>
          {siniflar.map(([s, n]) => `${n} ${SINIF_ADI[s] ?? s}`).join(" · ")}
          {f.hatali > 0 && ` · ${f.hatali} okunamadı`}
          {f.zaman && ` · ${f.model}, ${tarihSaat(f.zaman)}`}.
          {" "}Model yanılabilir; belgeyi fotoğraftan kendiniz de kontrol edin.
        </p>
      )}
    </Bolum>
  );
}
