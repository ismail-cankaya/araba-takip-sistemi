import BildirimAyari from "@/legacy/components/BildirimAyari";
import { api, sayi, tarihSaat, type Yakalama } from "@/legacy/lib/api";

export const dynamic = "force-dynamic";

export default async function Sayfa() {
  let kayitlar: Yakalama[] = [];
  let hata: string | null = null;
  try {
    kayitlar = await api<Yakalama[]>("/api/yakalamalar?adet=100");
  } catch (e) {
    hata = (e as Error).message;
  }
  return (
    <>
      <h1>Kayıtlar</h1>
      <BildirimAyari />
      {hata && <p className="hata">{hata}</p>}
      {!hata && kayitlar.length === 0 && <div className="kart soluk">Henüz kayıt yok. Eklenti kurulumu aşağıda.</div>}
      {kayitlar.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Zaman</th><th>Arama</th><th>Kaynak</th><th className="sayi">Sayfa</th>
              <th className="sayi">Okunan</th><th className="sayi">Yeni</th><th className="sayi">Fiyat değişen</th>
              <th className="sayi gizle-mobil">Filtre dışı</th><th>Durum</th>
            </tr>
          </thead>
          <tbody>
            {kayitlar.map((k) => (
              <tr key={k.id}>
                <td>{tarihSaat(k.zaman)}</td>
                <td>{k.arama_adi}</td>
                <td><a href={k.sayfa_url} target="_blank" rel="noreferrer">{k.kaynak}</a></td>
                <td className="sayi">{k.sayfa_no ?? "—"}</td>
                <td className="sayi">{sayi(k.okunan)}{k.site_toplam != null && <span className="soluk"> / {sayi(k.site_toplam)}</span>}</td>
                <td className="sayi">{k.yeni}</td>
                <td className="sayi">{k.fiyat_degisen}</td>
                <td className="sayi gizle-mobil">{k.filtre_disi}</td>
                <td className={k.durum === "tamam" ? "tamam" : "hata"}>{k.durum === "tamam" ? "tamam" : `hata: ${k.hata_mesaji}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <h2>Eklentiyi kurma</h2>
      <div className="kart">
        <ol>
          <li>Chrome’da <code>chrome://extensions</code> adresini açın, sağ üstten <b>Geliştirici modu</b>nu açın.</li>
          <li><b>Paketlenmemiş öğe yükle</b> deyip proje klasöründeki <code>extension</code> klasörünü seçin.</li>
          <li>Araç çubuğundaki yapboz simgesinden <b>Araba Fiyat Takip - Kaydet</b>’i sabitleyin.</li>
          <li>Aramalar sayfasındaki “arabam.com’da aç” linkiyle sonuç sayfasını açın, eklenti simgesine tıklayıp <b>Kaydet</b> deyin.</li>
          <li>Sonraki sayfalar için sitede sayfa değiştirip yine <b>Kaydet</b> deyin.</li>
        </ol>
        <p className="soluk">Eklenti yalnızca siz tıkladığınızda, ekranda açık olan sayfayı okur ve bu bilgisayardaki sisteme gönderir.</p>
      </div>
    </>
  );
}
