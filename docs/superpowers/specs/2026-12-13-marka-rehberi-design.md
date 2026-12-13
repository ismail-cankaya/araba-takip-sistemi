# Marka Rehberi — Tasarım

## Amaç
Toplanan tüm ilanları marka → model sırasıyla gezip bir modelin piyasasını tek sayfada görmek: yıla göre fiyat
aralığı, fiyat eğilimi, hasar durumu hesaba katılmış fırsat sıralaması ve o modelin tüm ilanları.

## Kararlar (İsmail)
- Ad: **Marka Rehberi**, menüde **Araçlar** grubunda.
- Akış: marka listesi → modelleri → model özet sayfası.
- Özet sayfası: yıl seçilebilen fiyat aralığı grafiği (düşük / orta / yüksek); Piyasa sayfasındaki haftalık
  eğilim grafiği ve "ne zaman almalı" bölümü buraya taşınır; fırsat sıralaması (önce 10 ilan, kaydırdıkça devamı); en altta
  "Tüm ilanları gör" (ilan listesine marka/model filtresiyle).
- Fırsat listesi: her ilan kendi hasar sınıfındaki (hasarsız / boyalı / değişenli) benzerleriyle
  karşılaştırılır; ağır hasarlılar listeye alınmaz.
- Fırsat listesinde **sabit yüzde eşiği yok**: her ilan, sınıfının ortalamasına göre bir fiyat kategorisi alır;
  liste en iyi fırsattan en kötüsüne sıralanır; önce en iyi 10 gösterilir, aşağı kaydırdıkça sonrakiler yüklenir.
- Eski `/piyasa` yeni bölüme yönlenir; menüdeki Piyasa girişi kalkar (Seçenek A: yeni bölüm Piyasa'yı içine alır).
  **Ancak** eski Piyasa sayfası, İsmail yeni bölümü elle deneyip beğenene kadar yerinde kalır; silme/yönlendirme ayrı son adımdır ve onayıyla yapılır.
- Az ilan olan model/yıl (ör. 3 ilan): grafikte ve fırsat etiketlerinde "az veri" uyarısı.

## Yaklaşımlar
- **A (seçilen):** Marka Rehberi Piyasa'yı içine alır; tek sayfa, tek model seçici.
- B: İkisi ayrı kalır — reddedildi: aynı grafikler iki yerde olurdu.

## Claude'un kararları (düzeltilebilir)
- **Adresler:** `/rehber` (markalar), `/rehber/[marka]` (modeller), `/rehber/[marka]/[model]?yil=2010` (özet).
  `/piyasa?model=renault/clio` → `/rehber/renault/clio`, `/piyasa` → `/rehber`.
- **Fiyat bantları** (yayındaki, tekilleştirilmiş ilanlar üzerinden): alt çeyrek (≤ %25) "düşük", %25–%75 "orta",
  üst çeyrek (≥ %75) "yüksek". Kutucuklar: en düşük, ortanca, en yüksek ve bant sınırları.
  - "Tüm yıllar": her yıl için en düşük–en yüksek aralık çubuğu + ortanca işareti.
  - Bir yıl seçilince: o yılın ilanları ucuzdan pahalıya sıralı noktalar, banda göre renkli; noktaya dokununca ilan açılır.
- **Hasar sınıfı** (`ilan.hasar` alanından): ağır hasar → `agir` (listeye girmez); değişen parça → `degisenli`;
  boyalı/lokal boyalı parça → `boyali`; hem boyasız hem değişensiz kesin → `hasarsiz`; aksi → `bilinmiyor`
  (kendi sınıfı olarak karşılaştırılır, kartta "hasar bilinmiyor" rozeti). Tramer tutarı sınıfa katılmaz.
- **Sınıf içi karşılaştırma:** modelin mevcut yıl/km/vites fiyat modeli (GrupModeli) uydurulur; her ilan için
  fiyat/tahmin oranı alınır; ilanın oranı kendi sınıfının ortalama oranına bölünür → `sinif_sapma_yuzde`
  (eksi = sınıf ortalamasından ucuz). "Ortalama" olarak **ortanca** kullanılır: tek bir hatalı/aşırı fiyat
  ortalamayı kaydırıp bütün sınıfı yanlış göstermesin. Sınıfta en az 3 ilan yoksa o sınıf karşılaştırılamaz ve
  listeye girmez.
- **Az veri** (eşik 5 ilan): yılda 5'ten az ilan → grafikte o yıl soluk + uyarı; fırsat ilanının sınıfında ya da
  yılında 5'ten az ilan → kartta "Az veri" rozeti ve nedeni (ör. "boyalı sınıfında yalnız 3 ilan"). İlgilenmiyorum/satıldı işaretli ve hasar tercihine göre gizlenen ilanlar listeye girmez.
- **Sıralama ve sayfalama:** eşik yok; uygun olan **tüm** ilanlar `sinif_sapma_yuzde`'ye göre artan sıralanır
  (en iyi fırsat en üstte, eşitlikte düşük fiyat önce). API sayfalı (`sayfa`, `adet=10`, yanıtta `toplam`); arayüz
  ilk 10'u gösterir, liste sonuna yaklaşınca sonraki 10'u yükler (yedek olarak "Daha fazla göster" düğmesi).
- **Fiyat kategorisi** (yalnız etiket, filtre değil; sınıf ortalamasına göre fark):
  ≤ −%10 "Çok uygun", −%10 … −%3 "Uygun", −%3 … +%3 "Piyasa fiyatı", +%3 … +%10 "Pahalı", > +%10 "Çok pahalı".
  Kartta: "Çok uygun · değişenli benzerlerinden %12 ucuz".
- Bölümün adı "Piyasanın altındaki ilanlar" yerine **"Fırsat sıralaması"** (artık pahalılar da listenin sonunda).
- Ilan listesine `marka_anahtar`, `model_anahtar`, `yil` filtresi; listede kaldırılabilir bir "Renault Clio · 2010 ×" çipi.
- `features/piyasa` API/tipleri kalır (Aracımı satarsam sayfası `ModelSecimi`/`useModeller` kullanıyor);
  `PiyasaEkrani` ve yıl-fiyat nokta grafiği silinir, yerine `features/rehber` gelir.

## Kapsam dışı
Satış fiyatı tahmini, mevsimsellik, tramer tutarına göre ayrıca sınıflama, marka sayfasında grafik.

## Son adım (İsmail onayıyla, 2026-12-13)

Eski Piyasa sayfası kaldırıldı; Marka Rehberi'nin içeriği onun yerine geçti ve adı **Piyasa** oldu. Menüde tek "Piyasa" girişi
(Takip grubunda, eski yerinde), adresler `/piyasa`, `/piyasa/{marka}`, `/piyasa/{marka}/{model}`. `/rehber/...` adresleri ve eski
`/piyasa?model=marka/model` bağlantıları yeni adreslere yönlenir. Haftalık grafik ve "Ne zaman almalı?" `features/piyasa` içinde
kendi dosyalarına taşındı; eski yıl-fiyat dağılım grafiği yerini yıl seçimli grafiğe bıraktı.
