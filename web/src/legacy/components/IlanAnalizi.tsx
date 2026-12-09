"use client";

import { useEffect, useState } from "react";
import PiyasaRozeti from "@/legacy/components/PiyasaRozeti";
import { type AciklamaAlanlari, api, type IlanDetay, type SoruListesi, tarihSaat, tl } from "@/legacy/lib/api";

const evetHayir = (v: boolean | null) => (v == null ? "—" : v ? "Evet" : "Hayır");
const liste = (v: string[] | null) => (v == null ? "—" : v.length ? v.join(", ") : "Yok");

export function PiyasaKarti({ ilan }: { ilan: IlanDetay }) {
  const d = ilan.degerleme;
  return (
    <div className="kart" style={{ marginTop: 16 }}>
      <h2 style={{ marginTop: 0 }}>Piyasa değeri {d && <PiyasaRozeti sapma={d.sapma_yuzde} />}</h2>
      {d ? (
        <>
          <dl className="ozellikler">
            <dt>Tahmini adil değer</dt><dd><b>{tl(d.adil_deger)}</b></dd>
            <dt>Olağan aralık</dt><dd>{tl(d.alt)} – {tl(d.ust)}</dd>
            <dt>Bu ilan</dt><dd>{tl(ilan.son_fiyat)} ({d.sapma_yuzde > 0 ? "+" : ""}{d.sapma_yuzde.toLocaleString("tr-TR")}%)</dd>
            <dt>Karşılaştırılan</dt><dd>{d.orneklem} ilan (aynı marka ve model, son 60 gün)</dd>
          </dl>
          {d.uyari && <div className="uyari-kutu">{d.uyari}</div>}
          <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>
            Tahmin yıl, km ve vitese göre ilan fiyatlarından hesaplanır; paket, hasar ve donanım farkını görmez.
            İlan fiyatı satış fiyatı değildir, gerçek satışlar genelde daha düşüktür.
          </p>
        </>
      ) : (
        <p className="soluk" style={{ margin: 0 }}>
          Yetersiz veri: bu model için {ilan.degerleme_yetersiz?.orneklem ?? 0} ilan var, tahmin için en az{" "}
          {ilan.degerleme_yetersiz?.gereken ?? 30} ilan gerekiyor. Daha fazla sayfa kaydettikçe hesaplanır.
        </p>
      )}
    </div>
  );
}

export function AciklamaKarti({ ilan }: { ilan: IlanDetay }) {
  const a = ilan.aciklama;
  if (!a) {
    return (
      <div className="kart" style={{ marginTop: 16 }}>
        <h2 style={{ marginTop: 0 }}>Açıklama analizi</h2>
        <p className="soluk" style={{ margin: 0 }}>
          Henüz yok. İlanı sitede açıp eklentiye tıklayın, &quot;Açıklamayı analiz et&quot; deyin: hasar, tramer, boya ve
          değişen bilgileri yerel modelle çıkarılır. Açıklamanın kendisi saklanmaz.
        </p>
      </div>
    );
  }
  const x: AciklamaAlanlari = a.alanlar;
  return (
    <div className="kart" style={{ marginTop: 16 }}>
      <h2 style={{ marginTop: 0 }}>Açıklama analizi</h2>
      <dl className="ozellikler">
        <dt>Hasar kaydı</dt><dd>{evetHayir(x.hasar_kaydi)}{x.tramer_tutari ? ` · ${tl(x.tramer_tutari)}` : ""}</dd>
        <dt>Ağır hasar</dt><dd>{evetHayir(x.agir_hasar)}</dd>
        <dt>Değişen</dt><dd>{liste(x.degisen_parcalar)}</dd>
        <dt>Boyalı</dt><dd>{liste(x.boyali_parcalar)}</dd>
        <dt>Lokal boyalı</dt><dd>{liste(x.lokal_boyali_parcalar)}</dd>
        <dt>Ekspertiz raporu</dt><dd>{evetHayir(x.ekspertiz_var)}</dd>
        <dt>Takas / acil / pazarlık</dt><dd>{evetHayir(x.takas)} / {evetHayir(x.acil)} / {evetHayir(x.pazarlik)}</dd>
      </dl>
      {x.sinyaller?.length > 0 && <ul style={{ margin: "10px 0 0", paddingLeft: 18 }}>{x.sinyaller.map((s) => <li key={s}>{s}</li>)}</ul>}
      <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>
        {a.durum === "tamam" ? `${a.kaynak} · ${tarihSaat(a.zaman)}` : `Yerel model çalışmadı, yalnızca kural sonucu (${a.hata}). Eklentiden tekrar gönderebilirsiniz.`}
        {" "}Model yanılabilir; satıcıya ve ekspertize mutlaka doğrulatın.
      </p>
    </div>
  );
}

export function SorularKarti({ id }: { id: number }) {
  const [s, setS] = useState<SoruListesi | null>(null);
  const [durum, setDurum] = useState<string | null>(null);

  useEffect(() => {
    api<SoruListesi>(`/api/ilanlar/${id}/sorular`).then(setS).catch((e) => setDurum(e.message));
  }, [id]);

  async function aiIste() {
    setDurum("Bulut modeline soruluyor…");
    try {
      setS(await api<SoruListesi>(`/api/ilanlar/${id}/sorular/ai`, { method: "POST" }));
      setDurum(null);
    } catch (e) {
      setDurum((e as Error).message);
    }
  }

  return (
    <div className="kart" style={{ marginTop: 16 }}>
      <h2 style={{ marginTop: 0 }}>Satıcıya sorulacaklar</h2>
      {s && <ol className="sorular">{s.kural.map((q) => <li key={q}>{q}</li>)}</ol>}
      {s?.ai && (
        <>
          <h3 style={{ fontSize: 14, margin: "14px 0 6px" }}>Bu araca özel (AI)</h3>
          <ol className="sorular">{s.ai.map((q) => <li key={q}>{q}</li>)}</ol>
        </>
      )}
      {s && !s.ai && (s.ai_kullanilabilir
        ? <button style={{ marginTop: 12 }} onClick={aiIste}>AI ile araca özel sorular üret</button>
        : <p className="soluk" style={{ fontSize: 12, marginBottom: 0 }}>Araca özel AI soruları için .env dosyasına ANTHROPIC_API_KEY ekleyin.</p>)}
      {durum && <p className="soluk">{durum}</p>}
    </div>
  );
}
