import Link from "next/link";
import TaramaDugmeleri from "@/legacy/components/TaramaDugmeleri";
import {
  api, type Arama, FILTRE_ADLARI, GUN_ADLARI, MOD_ADLARI, type ProgramSatiri, sayi, SITE_ADLARI, tarihSaat, type TaramaSitesi,
} from "@/legacy/lib/api";

export const dynamic = "force-dynamic";

const YAKIT: Record<string, string> = { benzin: "Benzin", benzin_lpg: "Benzin+LPG", dizel: "Dizel", hibrit: "Hibrit", elektrik: "Elektrik" };

function ozet(a: Arama): string {
  const f = a.filtreler;
  const p: string[] = [];
  const aralik = (ad: string, alt: number | null, ust: number | null, birim = "", bicim = sayi) =>
    alt != null || ust != null ? p.push(`${ad} ${alt != null ? bicim(alt) : ""}–${ust != null ? bicim(ust) : ""}${birim}`) : 0;
  if (f.modeller.length) p.push(f.modeller.map((m) => m.replace("/", " ")).join(", "));
  else if (f.markalar.length) p.push(f.markalar.join(", "));
  aralik("yıl", f.yil_min, f.yil_max, "", String);
  aralik("km", f.km_min, f.km_max);
  aralik("fiyat", f.fiyat_min, f.fiyat_max, " TL");
  if (f.yakitlar.length) p.push(f.yakitlar.map((y) => YAKIT[y] ?? y).join("/"));
  if (f.iller.length) p.push(`${f.iller.length} il`);
  return p.join(" · ") || "Filtre yok";
}

function gunler(g: number[]): string {
  if (g.length === 7) return "her gün";
  if (g.join() === "0,1,2,3,4") return "hafta içi";
  if (g.join() === "5,6") return "hafta sonu";
  return g.map((x) => GUN_ADLARI[x]).join(", ");
}

const programMetni = (p: ProgramSatiri) =>
  `${gunler(p.gunler)} ${p.saat} ${MOD_ADLARI[p.mod].toLowerCase()} (${p.siteler.map((s) => SITE_ADLARI[s]).join(", ")})`;

function siteler(a: Arama): TaramaSitesi[] {
  const s: TaramaSitesi[] = [];
  if (a.arabam_linkleri.length) s.push("arabam");
  if (a.linkler.sahibinden.length) s.push("sahibinden");
  return s;
}

export default async function Sayfa() {
  let aramalar: Arama[] = [];
  let hata: string | null = null;
  try {
    aramalar = await api<Arama[]>("/api/aramalar");
  } catch (e) {
    hata = (e as Error).message;
  }
  return (
    <>
      <div className="arac-cubugu" style={{ justifyContent: "space-between" }}>
        <h1 style={{ margin: 0 }}>Aramalar</h1>
        <Link className="dugme ana" href="/aramalar/yeni">+ Yeni arama</Link>
      </div>
      {hata && <p className="hata">Sistem çalışmıyor olabilir: {hata}</p>}
      {!hata && aramalar.length === 0 && <div className="kart soluk">Henüz arama yok.</div>}
      <div style={{ display: "grid", gap: 14 }}>
        {aramalar.map((a) => (
          <div className="kart" key={a.id}>
            <div className="arac-cubugu" style={{ justifyContent: "space-between", marginBottom: 6 }}>
              <strong style={{ fontSize: 16 }}>
                {a.ad} {!a.aktif && <span className="rozet kaynak">pasif</span>}
              </strong>
              <span>
                <Link href={`/ilanlar?arama_id=${a.id}`}>{sayi(a.ilan_sayisi)} ilan</Link>
                {" · "}
                <Link href={`/aramalar/${a.id}`}>Düzenle</Link>
              </span>
            </div>
            <div className="soluk">{ozet(a)}</div>
            <div className="soluk">
              Son kayıt: {tarihSaat(a.son_kayit)} ·{" "}
              {a.otomatik
                ? <>Otomatik tarama: {a.program.length ? a.program.map(programMetni).join(" · ") : "program yok"}</>
                : <>Hatırlatma: {a.bildirim ? a.saatler.join(", ") : "kapalı"}</>}
            </div>
            <TaramaDugmeleri aramaId={a.id} siteler={siteler(a)} />
            <div className="linkler" style={{ marginTop: 8 }}>
              {a.arabam_linkleri.map((l, i) => (
                <div key={l}><a href={l} target="_blank" rel="noreferrer">arabam.com’da aç{a.arabam_linkleri.length > 1 ? ` (${i + 1})` : ""} ↗</a></div>
              ))}
              {a.linkler.sahibinden.map((l, i) => (
                <div key={l}><a href={l} target="_blank" rel="noreferrer">sahibinden.com’da aç{a.linkler.sahibinden.length > 1 ? ` (${i + 1})` : ""} ↗</a></div>
              ))}
            </div>
            {a.yerel_filtreler.length > 0 && (
              <small className="soluk">Sitede uygulanmayan filtreler: {a.yerel_filtreler.map((x) => FILTRE_ADLARI[x] ?? x).join(", ")}</small>
            )}
          </div>
        ))}
      </div>
    </>
  );
}
