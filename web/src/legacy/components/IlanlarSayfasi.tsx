"use client";

import Link from "next/link";
import PiyasaRozeti from "@/legacy/components/PiyasaRozeti";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, type Arama, type IlanListesi, type IlanOzet, sayi, tl } from "@/legacy/lib/api";

export type IlanSorgusu = {
  arama_id: string;
  siralama: string;
  kaynak: string;
  sadece_takip: boolean;
  ilgilenmiyorum_gizle: boolean;
  sayfa: number;
};

const ADET = 50;
const SIRALAMALAR: [string, string][] = [
  ["yeni", "En yeni"],
  ["fiyat_artan", "Fiyat (artan)"],
  ["fiyat_azalan", "Fiyat (azalan)"],
  ["km", "Km (az)"],
  ["yil", "Yıl (yeni)"],
  ["dusus", "En çok düşen"],
  ["firsat", "Fırsat (piyasanın en altında)"],
  ["kisisel", "Bana uygun (kararlarıma göre)"],
];

function sorguMetni(s: IlanSorgusu) {
  const p = new URLSearchParams();
  if (s.arama_id) p.set("arama_id", s.arama_id);
  p.set("siralama", s.siralama);
  if (s.kaynak) p.set("kaynak", s.kaynak);
  if (s.sadece_takip) p.set("sadece_takip", "true");
  p.set("ilgilenmiyorum_gizle", String(s.ilgilenmiyorum_gizle));
  p.set("sayfa", String(s.sayfa));
  return p.toString();
}

export default function IlanlarSayfasi({ baslangic }: { baslangic: IlanSorgusu }) {
  const router = useRouter();
  const [sorgu, setSorgu] = useState(baslangic);
  const [aramalar, setAramalar] = useState<Arama[]>([]);
  const [liste, setListe] = useState<IlanListesi | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  useEffect(() => {
    api<Arama[]>("/api/aramalar").then(setAramalar).catch((e) => setHata(e.message));
  }, []);

  const [yenile, setYenile] = useState(0);

  useEffect(() => {
    router.replace(`/ilanlar?${sorguMetni(sorgu)}`, { scroll: false });
    let iptal = false;
    api<IlanListesi>(`/api/ilanlar?${sorguMetni(sorgu)}&adet=${ADET}`)
      .then((l) => { if (!iptal) { setListe(l); setHata(null); } })
      .catch((e) => { if (!iptal) setHata(e.message); });
    return () => { iptal = true; };
  }, [sorgu, router, yenile]);

  const degistir = (d: Partial<IlanSorgusu>) => setSorgu((s) => ({ ...s, sayfa: 1, ...d }));

  async function isaretle(ilan: IlanOzet, alan: "takip" | "ilgilenmiyorum") {
    await api(`/api/ilanlar/${ilan.id}`, { method: "PATCH", body: JSON.stringify({ [alan]: !ilan[alan] }) });
    setYenile((n) => n + 1);
  }

  const toplamSayfa = liste ? Math.max(1, Math.ceil(liste.toplam / ADET)) : 1;

  return (
    <>
      <h1>İlanlar</h1>
      <div className="arac-cubugu">
        <label>
          Arama
          <select value={sorgu.arama_id} onChange={(e) => degistir({ arama_id: e.target.value })}>
            <option value="">Tümü</option>
            {aramalar.map((a) => (
              <option key={a.id} value={a.id}>{a.ad}</option>
            ))}
          </select>
        </label>
        <label>
          Sırala
          <select value={sorgu.siralama} onChange={(e) => degistir({ siralama: e.target.value })}>
            {SIRALAMALAR.map(([k, ad]) => <option key={k} value={k}>{ad}</option>)}
          </select>
        </label>
        <label>
          Kaynak
          <select value={sorgu.kaynak} onChange={(e) => degistir({ kaynak: e.target.value })}>
            <option value="">Hepsi</option>
            <option value="arabam">arabam.com</option>
            <option value="sahibinden">sahibinden.com</option>
          </select>
        </label>
        <label>
          <input type="checkbox" checked={sorgu.ilgilenmiyorum_gizle}
            onChange={(e) => degistir({ ilgilenmiyorum_gizle: e.target.checked })} />
          İlgilenmiyorumları gizle
        </label>
        <label>
          <input type="checkbox" checked={sorgu.sadece_takip}
            onChange={(e) => degistir({ sadece_takip: e.target.checked })} />
          Sadece takip
        </label>
        <span className="soluk">{liste ? `${sayi(liste.toplam)} ilan` : ""}</span>
      </div>

      {hata && <p className="hata">Liste alınamadı: {hata}</p>}
      {liste && liste.ogeler.length === 0 && (
        <div className="kart soluk">
          Henüz ilan yok. <Link href="/aramalar">Bir arama tanımlayın</Link>, sitede arama sayfasını açın ve
          eklentiyle kaydedin.
        </div>
      )}
      {liste && liste.ogeler.length > 0 && (
        <table>
          <thead>
            <tr>
              <th className="gizle-mobil"></th>
              <th>Araç</th>
              <th className="sayi">Yıl</th>
              <th className="sayi">Km</th>
              <th className="sayi">Fiyat</th>
              <th className="gizle-mobil">İl</th>
              <th className="sayi gizle-mobil">Gün</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {liste.ogeler.map((i) => (
              <tr key={i.id} className={i.ilgilenmiyorum ? "soluk-satir" : ""}>
                <td className="gizle-mobil">
                  {i.resim_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img className="resim" src={i.resim_url} alt="" loading="lazy" referrerPolicy="no-referrer"
                      onError={(e) => { e.currentTarget.style.visibility = "hidden"; }} />
                  ) : <div className="resim" />}
                </td>
                <td>
                  <Link href={`/ilanlar/${i.id}`}>{i.model_adi ?? "—"}</Link>
                  {i.yeni && <span className="rozet yeni">YENİ</span>}
                  {i.dusus_yuzde != null && i.dusus_yuzde > 0 && (
                    <span className="rozet dusus">↓%{i.dusus_yuzde.toLocaleString("tr-TR")}</span>
                  )}
                  <PiyasaRozeti sapma={i.sapma_yuzde} />
                  <span className="rozet kaynak">{i.kaynak}</span>
                  {i.arac_ilan_sayisi > 1 && (
                    <span className="rozet kaynak" title="Aynı aracın başka ilanları da var (yeniden yayın ya da diğer site)">
                      +{i.arac_ilan_sayisi - 1} ilan
                    </span>
                  )}
                  {i.kisisel_puan != null && (
                    <span className="rozet kaynak" title="Takip ettiğiniz ve reddettiğiniz ilanlara benzerliği (0-100)">
                      uygunluk {i.kisisel_puan}
                    </span>
                  )}
                  {i.uymayan.length > 0 && (
                    <div className="soluk" style={{ fontSize: 12 }}>tercihinize uymuyor: {i.uymayan.join(", ")}</div>
                  )}
                </td>
                <td className="sayi">{i.yil ?? "—"}</td>
                <td className="sayi">{sayi(i.km)}</td>
                <td className="sayi">
                  {tl(i.son_fiyat)}
                  {i.onceki_fiyat != null && i.onceki_fiyat !== i.son_fiyat && (
                    <div className="soluk" style={{ fontSize: 12, textDecoration: "line-through" }}>{tl(i.onceki_fiyat)}</div>
                  )}
                </td>
                <td className="gizle-mobil">{i.il ?? "—"}</td>
                <td className="sayi gizle-mobil">{i.gun}</td>
                <td style={{ whiteSpace: "nowrap" }}>
                  <button onClick={() => isaretle(i, "takip")} title="Takip et">{i.takip ? "★ Takipte" : "☆ Takip"}</button>{" "}
                  <button onClick={() => isaretle(i, "ilgilenmiyorum")}
                    title={i.ilgilenmiyorum ? "Geri al" : "İlgilenmiyorum"}>{i.ilgilenmiyorum ? "↺" : "✕"}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {liste && toplamSayfa > 1 && (
        <div className="sayfalama">
          <button disabled={sorgu.sayfa <= 1} onClick={() => setSorgu((s) => ({ ...s, sayfa: s.sayfa - 1 }))}>‹ Önceki</button>
          <span>{sorgu.sayfa} / {toplamSayfa}</span>
          <button disabled={sorgu.sayfa >= toplamSayfa} onClick={() => setSorgu((s) => ({ ...s, sayfa: s.sayfa + 1 }))}>Sonraki ›</button>
        </div>
      )}
    </>
  );
}
