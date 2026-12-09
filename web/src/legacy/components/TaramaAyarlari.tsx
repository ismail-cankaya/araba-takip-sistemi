"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, CANLI_GORUNUM, type GenelTaramaAyarlari, SITE_ADLARI, type SiteOturumu, tarihSaat } from "@/legacy/lib/api";

function Cift({ ad, deger, degisti, aciklama }: {
  ad: string; deger: [number, number]; degisti: (v: [number, number]) => void; aciklama: string;
}) {
  return (
    <label className="alan">
      <span>{ad}</span>
      <div className="aralik">
        <input type="number" min={0} value={deger[0]} onChange={(e) => degisti([Number(e.target.value), deger[1]])} />
        <span>–</span>
        <input type="number" min={0} value={deger[1]} onChange={(e) => degisti([deger[0], Number(e.target.value)])} />
        <span className="soluk">sn</span>
      </div>
      <small className="soluk">{aciklama}</small>
    </label>
  );
}

function Sayi({ ad, deger, degisti, aciklama, adim = 1 }: {
  ad: string; deger: number; degisti: (v: number) => void; aciklama: string; adim?: number;
}) {
  return (
    <label className="alan">
      <span>{ad}</span>
      <input type="number" min={0} step={adim} value={deger} onChange={(e) => degisti(Number(e.target.value))} />
      <small className="soluk">{aciklama}</small>
    </label>
  );
}

export default function TaramaAyarlari() {
  const [a, setA] = useState<GenelTaramaAyarlari | null>(null);
  const [oturum, setOturum] = useState<SiteOturumu | null>(null);
  const [mesaj, setMesaj] = useState<{ metin: string; hata: boolean } | null>(null);
  const [girisDurumu, setGirisDurumu] = useState<string | null>(null);

  useEffect(() => {
    api<GenelTaramaAyarlari>("/api/taramalar/ayarlar").then(setA).catch((e) => setMesaj({ metin: e.message, hata: true }));
    api<{ sahibinden: SiteOturumu }>("/api/taramalar/oturum").then((o) => setOturum(o.sahibinden)).catch(() => {});
  }, []);

  async function kaydet(e: React.FormEvent) {
    e.preventDefault();
    try {
      setA(await api<GenelTaramaAyarlari>("/api/taramalar/ayarlar", { method: "PUT", body: JSON.stringify(a) }));
      setMesaj({ metin: "Kaydedildi.", hata: false });
    } catch (err) {
      setMesaj({ metin: (err as Error).message, hata: true });
    }
  }

  async function girisBaslat() {
    try {
      await api("/api/taramalar/giris", { method: "POST" });
      setGirisDurumu("Giriş işi sıraya eklendi. Tarayıcı açılınca canlı görünümden takip edin.");
    } catch (err) {
      setGirisDurumu((err as Error).message);
    }
  }

  if (!a) return <p className={mesaj?.hata ? "hata" : "soluk"}>{mesaj?.metin ?? "Yükleniyor…"}</p>;
  const g = (d: Partial<GenelTaramaAyarlari>) => setA({ ...a, ...d });

  return (
    <>
      <form onSubmit={kaydet} className="kart">
        <h2 style={{ marginTop: 0 }}>Otomatik tarama</h2>
        <div className="arac-cubugu">
          {Object.keys(SITE_ADLARI).map((s) => (
            <label key={s}>
              <input type="checkbox" checked={a.siteler[s] ?? false} onChange={(e) => g({ siteler: { ...a.siteler, [s]: e.target.checked } })} />
              {SITE_ADLARI[s]} taransın
            </label>
          ))}
        </div>
        <div className="izgara">
          <Cift ad="Sayfalar arası bekleme" deger={a.sayfa_bekleme} degisti={(v) => g({ sayfa_bekleme: v })}
            aciklama="Her seferinde bu aralıkta rastgele beklenir." />
          <Cift ad="İlan detayları arası bekleme" deger={a.detay_bekleme} degisti={(v) => g({ detay_bekleme: v })}
            aciklama="Detaylı modda iki ilan arasında." />
          <Sayi ad="Aynı arama için en az aralık (saat)" deger={a.en_az_aralik_saat} adim={0.5}
            degisti={(v) => g({ en_az_aralik_saat: v })} aciklama="Elle taramada uyarı verir, yine de başlatabilirsiniz." />
          <Sayi ad="Site başına günlük sayfa sınırı" deger={a.gunluk_sayfa} degisti={(v) => g({ gunluk_sayfa: v })}
            aciklama="Dolunca o gün o sitede tarama yapılmaz." />
          <Sayi ad="Site başına günlük ilan detayı sınırı" deger={a.gunluk_detay} degisti={(v) => g({ gunluk_detay: v })}
            aciklama="Detaylı modda açılan ilan sayısı." />
          <label className="alan">
            <span>Sessiz saatler</span>
            <div className="aralik">
              <input type="time" value={a.sessiz_baslangic} onChange={(e) => g({ sessiz_baslangic: e.target.value })} />
              <span>–</span>
              <input type="time" value={a.sessiz_bitis} onChange={(e) => g({ sessiz_bitis: e.target.value })} />
            </div>
            <small className="soluk">Bu aralıkta programlı tarama başlamaz (ikisi eşitse kapalı).</small>
          </label>
          <Sayi ad="Doğrulama / giriş için bekleme (dk)" deger={a.kullanici_bekleme_dk}
            degisti={(v) => g({ kullanici_bekleme_dk: v })} aciklama="Siz çözmezseniz o site atlanır." />
        </div>
        {mesaj && <p className={mesaj.hata ? "hata" : "tamam"}>{mesaj.metin}</p>}
        <button type="submit" className="ana" style={{ marginTop: 12 }}>Kaydet</button>
      </form>

      <h2>sahibinden.com oturumu</h2>
      <div className="kart">
        {oturum && (
          <dl className="ozellikler">
            <dt>Otomatik giriş bilgisi</dt>
            <dd>{oturum.bilgiler_var ? "var (.env)" : "yok: .env'e SAHIBINDEN_EPOSTA ve SAHIBINDEN_SIFRE yazılabilir"}</dd>
            <dt>Son başarılı giriş</dt><dd>{tarihSaat(oturum.son_giris ?? null)}</dd>
            <dt>Son otomatik deneme</dt><dd>{tarihSaat(oturum.son_deneme ?? null)}</dd>
            {oturum.basarisiz && (
              <><dt>Durum</dt><dd className="hata">Son otomatik giriş başarısız; bir kez canlı görünümden elle giriş yapın.</dd></>
            )}
          </dl>
        )}
        <p className="soluk">
          sahibinden.com zaman zaman “Gerçek kişi olduğunuzu doğrulayın” kutusu gösterir. Sistem bu kutuya tıklamaz:
          böyle bir durumda telefonunuza bildirim gelir, canlı görünümden kutuyu siz işaretlersiniz.
        </p>
        <div className="arac-cubugu" style={{ marginBottom: 0 }}>
          <button type="button" className="ana" onClick={girisBaslat}>sahibinden’e giriş yap</button>
          <a href={CANLI_GORUNUM} target="_blank" rel="noreferrer">Canlı görünüm ↗</a>
          <Link href="/taramalar">Taramalar</Link>
        </div>
        {girisDurumu && <p className="soluk">{girisDurumu}</p>}
      </div>
    </>
  );
}
