"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import ProgramDuzenleyici from "@/legacy/components/ProgramDuzenleyici";
import {
  anahtar, api, type Arama, type AramaGirdi, bosFiltreler, type DetaySecimi, FILTRE_ADLARI, type Filtreler, type Meta,
  varsayilanTaramaAyarlari,
} from "@/legacy/lib/api";

const DETAY_SECIMLERI: [DetaySecimi, string][] = [
  ["yeni", "Yeni ilanlar"], ["fiyat_degisen", "Fiyatı değişenler"], ["analizsiz", "Hiç analiz edilmemişler"], ["hepsi", "Hepsi"],
];

function Coklu({ secenekler, secili, degisti, arama = false }: {
  secenekler: { deger: string; ad: string }[];
  secili: string[];
  degisti: (v: string[]) => void;
  arama?: boolean;
}) {
  const [suzgec, setSuzgec] = useState("");
  const gorunen = arama && suzgec
    ? secenekler.filter((s) => anahtar(s.ad).includes(anahtar(suzgec)) || secili.includes(s.deger))
    : secenekler;
  return (
    <>
      {arama && <input type="text" placeholder="Ara…" value={suzgec} onChange={(e) => setSuzgec(e.target.value)} />}
      <div className="secimler">
        {gorunen.map((s) => (
          <label key={s.deger}>
            <input
              type="checkbox"
              checked={secili.includes(s.deger)}
              onChange={(e) => degisti(e.target.checked ? [...secili, s.deger] : secili.filter((x) => x !== s.deger))}
            />
            {s.ad}
          </label>
        ))}
        {gorunen.length === 0 && <span className="soluk">Seçenek yok</span>}
      </div>
    </>
  );
}

function Aralik({ ad, alt, ust, degisti, adim = 1 }: {
  ad: string; alt: number | null; ust: number | null; adim?: number;
  degisti: (alt: number | null, ust: number | null) => void;
}) {
  const sayi = (v: string) => (v === "" ? null : Number(v));
  return (
    <label className="alan">
      <span>{ad}</span>
      <div className="aralik">
        <input type="number" step={adim} placeholder="en az" value={alt ?? ""} onChange={(e) => degisti(sayi(e.target.value), ust)} />
        <span>–</span>
        <input type="number" step={adim} placeholder="en çok" value={ust ?? ""} onChange={(e) => degisti(alt, sayi(e.target.value))} />
      </div>
    </label>
  );
}

const satirlar = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);

export default function AramaFormu({ id }: { id?: string }) {
  const router = useRouter();
  const [meta, setMeta] = useState<Meta | null>(null);
  const [form, setForm] = useState<AramaGirdi>({
    ad: "", filtreler: bosFiltreler(), linkler: { arabam_ozel: [], sahibinden: [] },
    saatler: ["09:00", "20:00"], bildirim: true, aktif: true,
    otomatik: false, program: [], tarama_ayarlari: varsayilanTaramaAyarlari(),
  });
  const [sahibindenMetni, setSahibindenMetni] = useState("");
  const [ozelMetni, setOzelMetni] = useState("");
  const [saatMetni, setSaatMetni] = useState("09:00, 20:00");
  const [modelMarka, setModelMarka] = useState("");
  const [modelAdi, setModelAdi] = useState("");
  const [onizleme, setOnizleme] = useState<{ arabam_linkleri: string[]; yerel_filtreler: string[] } | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [cumle, setCumle] = useState("");
  const [cevirDurumu, setCevirDurumu] = useState<string | null>(null);

  useEffect(() => {
    api<Meta>("/api/meta").then(setMeta).catch((e) => setHata(e.message));
    if (id) {
      api<Arama>(`/api/aramalar/${id}`).then((a) => {
        setForm({ ad: a.ad, filtreler: { ...bosFiltreler(), ...a.filtreler }, linkler: a.linkler, saatler: a.saatler, bildirim: a.bildirim, aktif: a.aktif,
          otomatik: a.otomatik, program: a.program, tarama_ayarlari: { ...varsayilanTaramaAyarlari(), ...a.tarama_ayarlari } });
        setSahibindenMetni(a.linkler.sahibinden.join("\n"));
        setOzelMetni(a.linkler.arabam_ozel.join("\n"));
        setSaatMetni(a.saatler.join(", "));
      }).catch((e) => setHata(e.message));
    }
  }, [id]);

  useEffect(() => {
    const t = setTimeout(() => {
      api<{ arabam_linkleri: string[]; yerel_filtreler: string[] }>("/api/aramalar/onizleme", {
        method: "POST", body: JSON.stringify({ filtreler: form.filtreler }),
      }).then(setOnizleme).catch(() => setOnizleme(null));
    }, 300);
    return () => clearTimeout(t);
  }, [form.filtreler]);

  const f = form.filtreler;
  const fGuncelle = (d: Partial<Filtreler>) => setForm((s) => ({ ...s, filtreler: { ...s.filtreler, ...d } }));
  const markaAdi = useMemo(() => Object.fromEntries((meta?.markalar ?? []).map((m) => [m.anahtar, m.ad])), [meta]);

  function modelEkle() {
    if (!modelMarka || !modelAdi.trim()) return;
    const k = `${modelMarka}/${anahtar(modelAdi)}`;
    if (!f.modeller.includes(k)) fGuncelle({ modeller: [...f.modeller, k] });
    setModelAdi("");
  }

  async function kaydet(e: React.FormEvent) {
    e.preventDefault();
    const govde: AramaGirdi = {
      ...form,
      linkler: { sahibinden: satirlar(sahibindenMetni), arabam_ozel: satirlar(ozelMetni) },
      saatler: saatMetni.split(/[,\s]+/).map((s) => s.trim()).filter(Boolean),
    };
    try {
      await api(id ? `/api/aramalar/${id}` : "/api/aramalar", { method: id ? "PUT" : "POST", body: JSON.stringify(govde) });
      router.push("/aramalar");
      router.refresh();
    } catch (err) {
      setHata((err as Error).message);
    }
  }

  async function cumleyiCevir() {
    setCevirDurumu("Çevriliyor…");
    try {
      const s = await api<{ filtreler: Filtreler; cevrilemeyen: string[]; kaynak: string }>("/api/aramalar/serbest", {
        method: "POST", body: JSON.stringify({ metin: cumle }),
      });
      setForm((f) => ({ ...f, ad: f.ad || cumle.slice(0, 60), filtreler: { ...bosFiltreler(), ...s.filtreler } }));
      setCevirDurumu(
        `Filtreler dolduruldu (${s.kaynak}); aşağıda kontrol edip kaydedin.` +
        (s.cevrilemeyen.length ? ` Filtreye çevrilemeyen: ${s.cevrilemeyen.join(", ")} (ilan açıklamasından ve tramerden kontrol edilir).` : ""),
      );
    } catch (e) {
      setCevirDurumu((e as Error).message);
    }
  }

  async function sil() {
    if (!id || !window.confirm("Bu arama ve kayıt geçmişi silinsin mi? (İlanlar kalır.)")) return;
    await api(`/api/aramalar/${id}`, { method: "DELETE" });
    router.push("/aramalar");
    router.refresh();
  }

  const ta = form.tarama_ayarlari;
  const taGuncelle = (d: Partial<typeof ta>) => setForm({ ...form, tarama_ayarlari: { ...ta, ...d } });

  if (!meta) return <p className={hata ? "hata" : "soluk"}>{hata ?? "Yükleniyor…"}</p>;
  const secenek = (l: { anahtar: string; ad: string }[]) => l.map((x) => ({ deger: x.anahtar, ad: x.ad }));
  const duz = (l: string[]) => l.map((x) => ({ deger: x, ad: x }));

  return (
    <form onSubmit={kaydet}>
      <h1>{id ? "Aramayı düzenle" : "Yeni arama"}</h1>
      <div className="kart" style={{ marginBottom: 16 }}>
        <label className="alan">
          <span>Cümleyle anlat</span>
          <textarea value={cumle} onChange={(e) => setCumle(e.target.value)} rows={2}
            placeholder="ör. 2018 sonrası, dizel Passat, 150 bin km altı, 1,5 milyon altı, otomatik" />
        </label>
        <button type="button" onClick={cumleyiCevir} disabled={cumle.trim().length < 3}>Filtrelere çevir</button>
        {cevirDurumu && <p className="soluk" style={{ marginBottom: 0 }}>{cevirDurumu}</p>}
      </div>
      <div className="kart">
        <label className="alan">
          <span>Ad</span>
          <input type="text" required value={form.ad} onChange={(e) => setForm({ ...form, ad: e.target.value })} placeholder="ör. LPG ≤500 bin" />
        </label>

        <h2>Araç</h2>
        <div className="izgara">
          <div className="alan">
            <span>Marka</span>
            <Coklu arama secenekler={secenek(meta.markalar)} secili={f.markalar} degisti={(v) => fGuncelle({ markalar: v })} />
            <small className="soluk">Liste, arabam.com sayfası ilk kez kaydedildiğinde dolar.</small>
          </div>
          <div className="alan">
            <span>Model</span>
            <div className="aralik">
              <select value={modelMarka} onChange={(e) => setModelMarka(e.target.value)}>
                <option value="">Marka seç</option>
                {meta.markalar.map((m) => <option key={m.anahtar} value={m.anahtar}>{m.ad}</option>)}
              </select>
              <input type="text" list="model-onerileri" placeholder="model (ör. Clio)" value={modelAdi}
                onChange={(e) => setModelAdi(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); modelEkle(); } }} />
              <datalist id="model-onerileri">
                {(meta.modeller[modelMarka] ?? []).map((m) => <option key={m.anahtar} value={m.ad} />)}
              </datalist>
              <button type="button" onClick={modelEkle}>Ekle</button>
            </div>
            <div className="etiketler">
              {f.modeller.map((m) => {
                const [mk, md] = m.split("/");
                return (
                  <span className="etiket" key={m}>
                    {markaAdi[mk] ?? mk} {md}
                    <button type="button" onClick={() => fGuncelle({ modeller: f.modeller.filter((x) => x !== m) })}>×</button>
                  </span>
                );
              })}
            </div>
            <small className="soluk">Model seçerseniz her model için ayrı arabam.com linki üretilir.</small>
          </div>
        </div>

        <h2>Aralıklar</h2>
        <div className="izgara">
          <Aralik ad="Yıl" alt={f.yil_min} ust={f.yil_max} degisti={(a, u) => fGuncelle({ yil_min: a, yil_max: u })} />
          <Aralik ad="Km" adim={1000} alt={f.km_min} ust={f.km_max} degisti={(a, u) => fGuncelle({ km_min: a, km_max: u })} />
          <Aralik ad="Fiyat (TL)" adim={1000} alt={f.fiyat_min} ust={f.fiyat_max} degisti={(a, u) => fGuncelle({ fiyat_min: a, fiyat_max: u })} />
        </div>

        <h2>Özellikler</h2>
        <div className="izgara">
          <div className="alan"><span>Yakıt</span><Coklu secenekler={secenek(meta.yakitlar)} secili={f.yakitlar} degisti={(v) => fGuncelle({ yakitlar: v })} /></div>
          <div className="alan"><span>Vites</span><Coklu secenekler={secenek(meta.vitesler)} secili={f.vitesler} degisti={(v) => fGuncelle({ vitesler: v })} /></div>
          <div className="alan"><span>Satıcı</span><Coklu secenekler={secenek(meta.satici_tipleri)} secili={f.satici_tipleri} degisti={(v) => fGuncelle({ satici_tipleri: v })} /></div>
          <div className="alan"><span>Kasa tipi</span><Coklu secenekler={duz(meta.kasalar)} secili={f.kasalar} degisti={(v) => fGuncelle({ kasalar: v })} /></div>
          <div className="alan"><span>Renk</span><Coklu secenekler={duz(meta.renkler)} secili={f.renkler} degisti={(v) => fGuncelle({ renkler: v })} /></div>
          <div className="alan"><span>İl</span><Coklu arama secenekler={secenek(meta.iller)} secili={f.iller} degisti={(v) => fGuncelle({ iller: v })} /></div>
        </div>

        <h2>Site linkleri</h2>
        <div className="alan">
          <span>arabam.com (filtrelerden üretilen)</span>
          <div className="linkler">
            {(onizleme?.arabam_linkleri ?? []).map((l) => <div key={l}><a href={l} target="_blank" rel="noreferrer">{l}</a></div>)}
          </div>
          {onizleme && onizleme.yerel_filtreler.length > 0 && (
            <small className="soluk">
              Linke eklenemeyen filtreler: {onizleme.yerel_filtreler.map((x) => FILTRE_ADLARI[x] ?? x).join(", ")}.
              Sitede bu filtre uygulanmaz; kaydedilen ilanlar sistemde ayrıca süzülür.
            </small>
          )}
        </div>
        <label className="alan" style={{ marginTop: 12 }}>
          <span>arabam.com özel link (isteğe bağlı, satır başına bir link; doluysa üretilen yerine kullanılır)</span>
          <textarea value={ozelMetni} onChange={(e) => setOzelMetni(e.target.value)} />
        </label>
        <label className="alan" style={{ marginTop: 12 }}>
          <span>sahibinden.com linkleri (sitede filtreleyip adres çubuğundan kopyalayın; satır başına bir link)</span>
          <textarea value={sahibindenMetni} onChange={(e) => setSahibindenMetni(e.target.value)} />
        </label>

        <h2>Otomatik tarama</h2>
        <label style={{ display: "flex", gap: 6, alignItems: "center", marginBottom: 10 }}>
          <input type="checkbox" checked={form.otomatik} onChange={(e) => setForm({ ...form, otomatik: e.target.checked })} />
          Bu aramayı programa göre otomatik tara (siteye girmeniz gerekmez)
        </label>
        {form.otomatik && (
          <>
            <ProgramDuzenleyici satirlar={form.program} degisti={(program) => setForm({ ...form, program })} />
            <div className="izgara" style={{ marginTop: 12 }}>
              <label className="alan">
                <span>Site başına en çok sayfa</span>
                <input type="number" min={1} max={20} value={ta.azami_sayfa}
                  onChange={(e) => taGuncelle({ azami_sayfa: Number(e.target.value) })} />
                <small className="soluk">Bir sayfada 50 ilan (arabam.com).</small>
              </label>
              <label className="alan">
                <span>Detaylı modda en çok ilan</span>
                <input type="number" min={0} max={200} value={ta.azami_detay}
                  onChange={(e) => taGuncelle({ azami_detay: Number(e.target.value) })} />
                <small className="soluk">Açıklaması okunup analiz edilecek ilan sayısı.</small>
              </label>
              <div className="alan">
                <span>Detaylı modda hangi ilanlara girilsin</span>
                <div className="secimler">
                  {DETAY_SECIMLERI.map(([k, ad]) => (
                    <label key={k}>
                      <input type="checkbox" checked={ta.detay_secimi.includes(k)}
                        onChange={(e) => taGuncelle({ detay_secimi: e.target.checked ? [...ta.detay_secimi, k] : ta.detay_secimi.filter((x) => x !== k) })} />
                      {ad}
                    </label>
                  ))}
                </div>
              </div>
              <label className="alan">
                <span>Erken dur</span>
                <label><input type="checkbox" checked={ta.erken_dur} onChange={(e) => taGuncelle({ erken_dur: e.target.checked })} /> Bir sayfada yeni ya da fiyatı değişen ilan yoksa sonraki sayfalara geçme</label>
              </label>
            </div>
            <p className="soluk">Otomatik tarama açıkken “bakma zamanı” hatırlatması gönderilmez; her taramadan sonra özet gelir. Genel hız ve sınırlar <a href="/ayarlar">Ayarlar</a>’da.</p>
          </>
        )}

        <h2>Bildirim</h2>
        <div className="arac-cubugu">
          {!form.otomatik && (
            <label>Hatırlatma saatleri <input type="text" value={saatMetni} onChange={(e) => setSaatMetni(e.target.value)} placeholder="09:00, 20:00" /></label>
          )}
          <label><input type="checkbox" checked={form.bildirim} onChange={(e) => setForm({ ...form, bildirim: e.target.checked })} /> Bildirim gönder (telefon / Telegram)</label>
          <label><input type="checkbox" checked={form.aktif} onChange={(e) => setForm({ ...form, aktif: e.target.checked })} /> Aktif</label>
        </div>

        {hata && <p className="hata">{hata}</p>}
        <div style={{ display: "flex", gap: 8, marginTop: 16 }}>
          <button type="submit" className="ana">Kaydet</button>
          <button type="button" onClick={() => router.push("/aramalar")}>Vazgeç</button>
          {id && <button type="button" className="tehlike" style={{ marginLeft: "auto" }} onClick={sil}>Aramayı sil</button>}
        </div>
      </div>
    </form>
  );
}
