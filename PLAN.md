# Araba Fiyat Takip Uygulaması: Kapsamlı Plan

7 Aralık 2026 · İsmail
Kaynak doküman: https://claude.ai/artifact/TMPMAcaaCik8mPdjb9N4tY

## Özet

Fikir güçlü ve gerçek bir ihtiyaca dokunuyor: araba arayan biri her gün 3-4 siteyi aynı filtrelerle tek tek açıyor, piyasa değerini de bilmediği için bir ilanın pahalı mı ucuz mu olduğuna karar veremiyor. Önerilen sistem bu işi otomatikleştirir: kullanıcının kriterlerine uyan ilanları her gün toplar, tek bir listede birleştirir, fiyat geçmişini tutar ve gelişmiş bir yapay zekâ ile "bu ilan piyasanın altında mı, üstünde mi, neden" sorusuna cevap verir.

Cimri ile fark şu: Cimri aynı ürünü (ör. bir telefon modeli) mağazalar arasında karşılaştırır. İkinci el arabada her ilan tekildir (km, hasar, paket, renk farklı). Bu yüzden değer "en ucuzu bul"da değil, **"bu özelliklerdeki bir arabanın adil fiyatı ne, bu ilan ondan ne kadar sapıyor"** sorusundadır.

En önemli üç bulgu:

1. **Hukuki risk planın merkezinde olmalı.** sahibinden.com ve arabam.com kullanım koşulları otomatik veri toplamayı yasaklıyor ve bot engelleme kullanıyor. Kişisel kullanım ile ticari ürün arasındaki fark çok büyük (Eksikler ve riskler bölümü).
2. **Yerel AI'ya scraping için çoğu zaman gerek yok.** Sayfa okuma klasik kodla daha hızlı, ucuz ve güvenilir yapılır. Yerel model en çok ilan açıklamasından bilgi çıkarmada (hasar, değişen parça, tramer) işe yarar.
3. **Hedef: kişisel kullanım, kapsamlı özellik seti.** Sistem yalnızca senin için çalışacak ama fiyat geçmişi, adil değer, fırsat skoru, açıklama analizi ve pazarlık asistanı dahil tüm özellikleri içerecek. Kişisel kullanım hukuki riski düşük tutar; kapsam ise özellik sayısından gelir, kullanıcı sayısından değil.

## Kullanıcı akışı

Kullanıcı bir kez arama tanımlar, sistem her gün geri kalanını yapar ve sadece önemli değişiklikleri bildirir.

1. **Arama tanımı:** Kullanıcı kriterlerini girer: marka, model, yıl aralığı, km üst sınırı, yakıt, vites, şehir, bütçe, kabul edilebilir hasar düzeyi. Serbest metin de olabilir ("2018 sonrası, boyasız, dizel Passat, 1,5 milyon altı"); bunu yapay zekâ filtreye çevirir.
2. **Günlük toplama:** Zamanlayıcı her gün belirli saatlerde her kaynak için arama sonuç sayfalarını okur, yeni ve değişen ilanları kaydeder.
3. **Normalleştirme:** Farklı sitelerdeki alanlar tek şemaya çevrilir ("1.6 TDI" ile "1,6 TDi" aynı motor olur). Yerel model ilan açıklamasından hasar, değişen, boya, tramer tutarı gibi bilgileri çıkarır.
4. **Tekrar eşleştirme:** Aynı aracın farklı sitelerde veya yeniden yayınlanmış ilanları tek kayıtta birleştirilir.
5. **Fiyat analizi:** Her ilan için tahmini adil piyasa değeri hesaplanır, ilanın bu değerden sapması ve fiyat geçmişi (indirim, yeniden yayın) gösterilir.
6. **Gelişmiş AI rapor:** Günün özeti büyük bir modele gönderilir: "Bugün 14 yeni ilan var, 3'ü piyasanın %8+ altında, şu ilanda tramer kaydı açıklamada geçmiyor, sor" gibi.
7. **Bildirim:** Fırsat, fiyat düşüşü veya yeni eşleşme olduğunda Telegram, e-posta veya uygulama bildirimi gider. Kullanıcı ilanı "takip et", "ilgilenmiyorum" olarak işaretler; sistem bundan öğrenir.

## Mimari

Sistem altı katmandan oluşur ve her katman bir öncekinin çıktısını alır; yapay zekâ sadece iki yerde, metin okuma ve yorumlamada devreye girer.

Katmanlar (dokümandaki şemanın metin hâli):

1. **Kaynaklar:** sahibinden.com, arabam.com ve diğer ilan siteleri
2. **Toplama:** Playwright / httpx ile site başına adaptörler, zamanlayıcı
3. **Normalleştirme ve çıkarım:** tek şema + yerel LLM (Ollama) ile açıklamadan alan çıkarma
4. **Depolama:** PostgreSQL (ilanlar, fiyat görüntüleri, eşleşmeler)
5. **Analiz:** ML fiyat modeli (adil değer, fırsat skoru) + bulut LLM ile günlük rapor
6. **Sunum:** API (FastAPI) → web paneli, PWA, Telegram bildirimleri

Veri toplama işi klasik koddadır. Yerel model ilan açıklamalarını yapılandırır, fiyat tahmini ise ayrı bir ML modeliyle yapılır. Bulut modeli günde birkaç kez çağrılır ve sadece özet istatistik ile araç özelliklerini görür. Kesikli ok, kullanıcı geri bildiriminin bir sonraki günün aramasına dönmesini gösterir.

**Veri modeli (çekirdek tablolar):**

- `aramalar`: kullanıcının kriterleri, bildirim tercihi
- `ilanlar`: kaynak, kaynak ilan no, link, marka, model, paket, yıl, km, yakıt, vites, renk, şehir, satıcı tipi (galeri / sahibinden), ilk ve son görülme tarihi
- `fiyat_gorunttuleri`: ilan, tarih, fiyat (fiyat geçmişi buradan çıkar)
- `ilan_detay`: yerel modelin çıkardığı hasar, boyalı ve değişen parçalar, tramer tutarı, ekspertiz bilgisi, güven skoru
- `araclar`: tekrar eşleştirmeden sonra aynı fiziksel aracı temsil eden kayıt; birden çok ilan buna bağlanır

## Erişim: ev bilgisayarı, web ve mobil

Tüm iş evdeki bilgisayarda yapılır; bilgisayar ve telefon sadece sonuçları gösteren ekranlardır. Bu yüzden tek bir arka uç (API) yeterli, web ve mobil aynı API'yi kullanır.

**Evdeki bilgisayarda çalışanlar:** tarama işçisi ve zamanlayıcı, Ollama, PostgreSQL ve bir API sunucusu (Python FastAPI). Hepsi Docker Compose ile tek komutla ayağa kalkar ve bilgisayar açılınca otomatik başlar.

**Otomatik ve manuel tarama:**

- Otomatik: zamanlayıcı her arama için belirlediğin saatlerde (ör. 09:00 ve 20:00) çalışır. Bilgisayar o saatte kapalıysa açılınca kaçan taramayı bir kez yapar.
- Manuel: web veya telefondaki "Şimdi tara" düğmesi API'ye istek gönderir, tarama sıraya girer, ilerleme ekranda görünür. Bot engellemesine takılmamak için aynı arama için iki tarama arasında en az birkaç saat bekleme kuralı konur.

**Dışarıdan güvenli erişim.** Ev bilgisayarını doğrudan internete açmak (modemden port yönlendirme) önerilmez. Önerilen yol özel bir VPN ağı:

| Seçenek | Nasıl çalışır | Artı | Eksi |
| --- | --- | --- | --- |
| **Tailscale (önerilen)** | Ev bilgisayarı ve telefon aynı özel ağa katılır; panoya sadece senin cihazların erişir | Kurulumu birkaç dakika, port açmak gerekmez. Kişisel plan ücretsiz: 6 kullanıcı, sınırsız cihaz, ticari olmayan kullanım ([Tailscale fiyatlandırma](https://tailscale.com/pricing?plan=personal)) | Telefonda Tailscale uygulaması açık olmalı |
| Cloudflare Tunnel + giriş koruması | Ev bilgisayarı kendi alan adınla internetten erişilebilir olur | VPN uygulaması gerekmez | Alan adı ve giriş ayarı gerekir, sayfa internete açıktır |
| Bulut özet kopyası | Ev bilgisayarı sonuçları küçük bir bulut veritabanına yollar | Ev bilgisayarı kapalıyken bile sonuçlar görülür | Ek servis ve maliyet; manuel tarama yine ev bilgisayarı açıkken çalışır |

**Arayüz:**

- **Bilgisayarda web:** Next.js ile tam pano. Arama tanımlama, ilan listesi, fiyat geçmişi grafikleri, piyasa trendi, ilan karşılaştırma ve AI raporları burada.
- **Telefonda:** önce aynı web uygulamasının mobil uyumlu PWA sürümü (ana ekrana eklenir, uygulama gibi açılır). Telefonda daha sık bakılan şeyler öne çıkar: bugünün fırsatları, fiyatı düşenler, "Şimdi tara" düğmesi.
- **Yerel mobil uygulama gerekirse:** React Native (Expo) veya Flutter ile, aynı API'yi kullanarak. PWA ile başlayıp eksik kalırsa geçmek, iki ayrı arayüzü en baştan yazmaktan daha az iştir.
- **Bildirimler:** Telegram botu her durumda çalışır ve VPN gerektirmez; MVP için yeterli. Sonra PWA veya mobil uygulamaya push bildirim eklenebilir.

Ev bilgisayarının sürekli açık kalması gerekir. Enerji için uyku modunda zamanlanmış uyanış (BIOS/Windows görev zamanlayıcı) kullanılabilir, ama o durumda manuel tarama bilgisayar uyurken çalışmaz.

## Yerel AI'nın doğru yeri

Yerel bir modelin sitelerde "gezinip" fiyat okuması mümkün ama bu iş için en kötü araçtır. Arama sonuç sayfaları düzenli bir yapıya sahiptir; klasik bir okuyucu (HTML seçicileri veya sitenin kendi JSON verisi) aynı işi milisaniyeler içinde, hatasız ve bedava yapar. LLM tabanlı tarayıcı ajanı ise yavaş, pahalı ve zaman zaman yanlış sayı okur (ör. 1.250.000 yerine 125.000).

| İş | En iyi araç | Neden |
| --- | --- | --- |
| Arama sayfasından fiyat, km, yıl okuma | Klasik kod (Playwright + seçiciler) | Hızlı, deterministik, test edilebilir |
| Site tasarımı değişince seçicileri onarma | Yerel veya bulut LLM, geliştirme anında | Bozulan alanı tespit edip yeni seçici önerir |
| İlan açıklamasından hasar, değişen, boya, tramer tutarı çıkarma | **Yerel LLM** | Serbest metin, binlerce ilan, maliyet sıfır, veri dışarı çıkmaz |
| Kullanıcının serbest metin arama isteğini filtreye çevirme | Yerel LLM | Kısa, yapılandırılmış çıktı |
| Adil fiyat tahmini | **ML modeli** (LLM değil) | Sayısal tahminde regresyon çok daha iyi |
| Günlük yorum, karşılaştırma, "satana ne sormalıyım" | **Gelişmiş bulut modeli** | Muhakeme ve iyi Türkçe gerekir, günde birkaç çağrı yeter |

**Yerel model seçimi.** Ollama, v0.5'ten beri bir JSON şemasını `format` parametresiyle zorunlu kılabiliyor; model geçersiz JSON üretemiyor ([kaynak](https://insiderllm.com/guides/structured-output-local-llms/), Mayıs 2026). Bu, açıklamadan alan çıkarma için tam ihtiyacın olan şey. Aynı kaynağın önerileri:

- **16-24 GB ekran kartı:** Qwen 3.6-35B-A3B (MoE, ~22 GB Q4) veya Gemma 4 26B-A4B (~18 GB Q4). Gemma'da düşünme modunu kapatmak gerekiyor.
- **8-12 GB ekran kartı veya sadece CPU:** Qwen 2.5 7B gibi küçük bir model. İlan açıklaması kısa ve alanlar belli olduğu için bu boyut çoğu zaman yeter; 100-200 örnek ilanla doğruluk ölçülmeli.

Model adı ve sürümleri çok hızlı değişiyor; seçim kendi elle etiketlenmiş ilan setinle yapılmalı, isimle değil.

## Eksikler ve riskler

En büyük risk teknik değil hukuki: büyük ilan siteleri verilerini korumak için hem sözleşmeye hem teknolojiye yatırım yapıyor. Kişisel ve düşük hızlı kullanım ile veriyi ürün olarak başkalarına sunmak arasında risk düzeyi çok farklıdır. Bu bölüm hukuki görüş değildir; ürünleşmeden önce bir bilişim avukatına danışılmalı.

| Risk | Ne biliniyor | Etki | Azaltma |
| --- | --- | --- | --- |
| Kullanım koşulları | [arabam.com Bireysel Üyelik Sözleşmesi](https://www.arabam.com/bireysel-uyelik-sozlesmesi) m. 6.2: ilanlara toplu erişim, kopyalama, derleme ve başka veri tabanlarına aktarma hukuka aykırı sayılıyor, dava hakkı saklı. sahibinden.com 2024'te fiyat geçmişi gösteren bir tarayıcı eklentisini kullanan kişilerin girişini "kullanım koşullarına aykırı" diyerek engelledi ([Teknoblog](https://www.teknoblog.com/sahibinden-com-fiyat-gecmisini-gosteren-eklentiyi-engelliyor)). | Hesap kapatma, ihtarname, dava | Kişisel kullanımda kal; ilan metni ve fotoğrafı yeniden yayınlama, sadece link ve türetilmiş istatistik göster; ürünleşmede lisanslı veri veya ortaklık ara |
| Bot engelleme | sahibinden.com Cloudflare doğrulaması ve giriş duvarı kullanıyor, veri merkezi IP'lerini engelliyor, hızlı istekte HTTP 429 dönüyor ([Apify araç açıklaması](https://apify.com/rastriq/sahibinden-scraper)) | Toplama durur, IP veya hesap yasaklanır | Günde 1-2 kez, kriter başına birkaç sayfa; insan hızında gecikme; bulut sunucu yerine ev bağlantısı; engelleri aşmaya çalışmamak |
| Site değişiklikleri | Sayfa yapısı habersiz değişir | Sessizce boş veya yanlış veri | Her kaynak için "beklenen ilan sayısı" kontrolü ve hata alarmı |
| KVKK | İlanlarda satıcı adı, telefon, bazen plaka var. Kamuya açık olması verinin her amaçla işlenebileceği anlamına gelmez; KVKK'da aleniyet, verinin alenileştirilme amacıyla sınırlı | Kurul cezası, şikayet | Kişisel veri hiç saklama: satıcı adı, telefon, plaka toplanmaz; sadece araç özellikleri, fiyat, şehir, ilan linki |
| Tekrar ilanlar | Aynı araç hem sahibinden hem arabam.com'da, ayrıca galeriler aynı aracı silip yeniden yayınlayıp "yeni ilan" yapabiliyor | İstatistik çarpık, aynı fırsat iki kez bildirilir | Eşleştirme anahtarı: marka-model-yıl + km (±%1) + renk + şehir + fotoğraf benzerliği (perceptual hash) |
| Veri kalitesi | Yanlış km, "pazarlıklı" fiyat, döviz veya kapora ilanları, sahte ilanlar | Yanlış adil fiyat | Aykırı değer filtresi, minimum örnek sayısı, belirsizlik aralığı göstermek |
| İlan fiyatı ≠ satış fiyatı | Siteler sadece istenen fiyatı gösterir; gerçek satış genelde daha düşük | Adil değer sistematik yüksek çıkar | "İlan kalkmadan önceki son fiyat" ve "yayında kalma süresi" sinyalleri; bunu kullanıcıya açıkça söylemek |
| Enflasyon | TL fiyatlar aylık olarak kayıyor | Eski veri yanıltır | Modeli son 30-60 günle eğitmek, geçmişi endeksle düzeltmek |

**Olumlu bir gelişme:** 2025'ten beri araç ilanları Elektronik İlan Doğrulama Sistemi'nden (EİDS) geçiyor; 2 Haziran 2025'ten itibaren tüm araç ilanlarında yetki doğrulaması zorunlu ([arabam.com EİDS](https://www.arabam.com/yardim/eids-bireysel)). Bu sahte ilan oranını düşürür ve galeri ilanlarında plakanın görünmesi tekrar eşleştirmeyi kolaylaştırır (plaka yine de saklanmamalı, sadece eşleştirme anında özet değeri kullanılabilir).

**Pazar bağlamı:** Rekabet Kurulu, sahibinden.com'un ilan verilerini kendi araç alım hizmeti Otobid için kullanması şüphesiyle Ocak 2025'te soruşturma açtı; 25 Aralık 2025'te kamuya açık olmayan ilan verilerinin Otobid için kullanılmaması taahhüdüyle kapattı ([Alomaliye](https://www.alomaliye.com/2026/01/15/sahibinden-as-hakkinda-yurutulen-sorusturma-sonlandirildi/)). Bu, ilan verisinin bu pazarda stratejik bir varlık olduğunu ve platformların onu sıkı koruyacağını gösteriyor.

## Eklenebilecek özellikler

En yüksek değerli üç özellik fiyat geçmişi, adil piyasa değeri ve fırsat uyarısıdır; diğerleri bunların üzerine kurulur.

| Özellik | Ne yapar | Aşama |
| --- | --- | --- |
| Fiyat geçmişi | Her ilanın fiyat değişimleri, kaç gündür yayında olduğu, silinip yeniden açılıp açılmadığı | MVP |
| Fiyat düşüşü ve yeni ilan bildirimi | Takip edilen ilanda indirim veya kriterlere uyan yeni ilan | MVP |
| Adil piyasa değeri | Yıl, km, paket, hasar, şehir, satıcı tipine göre tahmin + güven aralığı | Faz 2 |
| Fırsat skoru | İlanın adil değerden sapması (ör. %-9) ve "çok ucuzsa neden olabilir" uyarısı | Faz 2 |
| Açıklama analizi | Hasar, değişen ve boyalı parça, tramer tutarı, ekspertiz durumu, "acil", "takas olur" gibi sinyaller | Faz 2 |
| Piyasa panosu | Seçilen model için medyan fiyat trendi, ilan sayısı, ortalama satış süresi | Faz 2 |
| Satıcıya sorulacaklar listesi | Gelişmiş AI, ilana özel soru listesi üretir (ör. "açıklamada tramer yok, tutarı nedir?") | Faz 2 |
| Tramer ve ekspertiz rehberi | Kullanıcının kendi yaptığı tramer sorgusunu (kişisel kullanımda, ücretli SMS veya e-Devlet) ve ekspertiz raporunu yükleyip yorumlatma | Faz 3 |
| Toplam sahip olma maliyeti | MTV, sigorta, yakıt, bilinen kronik arızalar | Faz 3 |
| "Ne zaman almalıyım" | Model bazında mevsimsel ve kampanya etkileri, sıfır araç fiyat zamlarının ikinci ele yansıması | Faz 3 |
| Pazarlık asistanı | Benzer ilanlara ve yayında kalma süresine dayanarak makul teklif aralığı | Faz 3 |
| Satıcı modu | Aracını satacak kişiye "bu fiyata koyarsan kaç günde satılır" tahmini | Faz 3 |

**Üründe şu an eksik olan:** kullanıcının gerçek kararlarından öğrenme. "İlgilenmiyorum" ve "aradım, satılmış" gibi geri bildirimleri toplanmazsa fırsat skoru kullanıcı için kişiselleşmez.

## Teknoloji önerileri

Tek dil (Python) ve tek veritabanı (PostgreSQL) ile başlamak, bu projeyi tek kişinin yürütebileceği boyutta tutar.

| Katman | Öneri | Alternatif | Not |
| --- | --- | --- | --- |
| Toplama | Python + Playwright (gerçek tarayıcı), basit sayfalarda httpx + selectolax | Scrapy | Her site için ayrı "adaptör" sınıfı, ortak şema |
| Zamanlama | cron veya APScheduler | Prefect, Airflow (büyüyünce) | Günde 1-2 çalışma, rastgele dakika |
| Yerel LLM | Ollama + JSON şeması (Pydantic) | llama.cpp, LM Studio | Model: donanıma göre (Yerel AI bölümü) |
| Veritabanı | PostgreSQL (ilanlar, fiyat anlık görüntüleri, eşleşmeler) | SQLite (sadece kişisel MVP) | Fiyat geçmişi için "snapshot" tablosu: ilan_id, tarih, fiyat |
| Tekrar tespiti | Kural tabanlı anahtar + imagehash (fotoğraf) + pg_trgm (metin benzerliği) | Embedding benzerliği (pgvector) | |
| Fiyat modeli | LightGBM veya CatBoost regresyonu, quantile ile aralık | Basit medyan/k-NN (ilk sürüm) | Model/yıl başına en az ~30 ilan yoksa tahmin göstermemek |
| Gelişmiş AI | Claude Sonnet 5.5 gibi güçlü bir bulut modeli, API ile | Diğer bulut modelleri | Sadece özet istatistik ve ilan özellikleri gönderilir, kişisel veri gönderilmez |
| Bildirim | Telegram botu | E-posta, push (mobil uygulamada) | MVP için en kolayı Telegram |
| Arayüz | Bilgisayarda Next.js web panosu; telefonda aynı uygulamanın PWA sürümü | Gerekirse React Native (Expo) veya Flutter mobil uygulama | |
| Çalıştırma yeri | Evdeki bilgisayar veya mini PC (Ollama için GPU) | Dış erişim: Tailscale (önerilen) veya Cloudflare Tunnel | Ev IP'si bot engellemeye daha az takılır |

**Resmî veri yolları (ürünleşme için):** ilan sitelerinin kurumsal iş birliği ve veri lisansları, galerilerin kendi stok entegrasyonları (galeriler ilanlarını zaten API'lerle birden çok siteye aktarıyor) ve kullanıcıların kendi eklediği ilan linkleri. Bunlar scraping'e göre yavaş ama sürdürülebilir.

## Yol haritası

Kişisel bir MVP 1-1,5 ayda çalışır hale gelebilir (tahmini, yarı zamanlı tek kişi); tüm özellikleri içeren kapsamlı kişisel sürüm ise toplam 4-5 ayda tamamlanır (tahmini).

Dört faz, üç kapı (dokümandaki şemanın metin hâli):

- **Faz 1 – MVP:** günlük toplama (1-2 kaynak), normalleştirme, fiyat geçmişi, fiyat düşüşü / yeni ilan bildirimi (Telegram), basit web listesi.
  - Kapı 1: en az iki haftalık fiyat geçmişi birikti mi, toplama kararlı mı?
- **Faz 2 – Analiz:** adil piyasa değeri, fırsat skoru, açıklama analizi (yerel LLM), piyasa panosu, satıcıya sorulacaklar, PWA.
  - Kapı 2: fiyat modeli ve açıklama çıkarımı yeterince doğru mu?
- **Faz 3 – Asistan:** tramer/ekspertiz yorumlama, toplam sahip olma maliyeti, "ne zaman almalıyım", pazarlık asistanı, satıcı modu.
  - Kapı 3: ürünleşme düşünülürse önce hukuki görüş ve lisanslı veri.
- **Faz 4 – (İsteğe bağlı) Genişleme:** yerel mobil uygulama, push bildirim, ek kaynaklar.

Her faz, bir sonrakine geçmeden önce ölçülebilir bir kapıdan geçer. Faz 1 en kritik aşamadır: günlük veri birikmeye başlamadan fiyat modeli ve fırsat skoru kurulamaz, çünkü ikisi de birkaç haftalık fiyat geçmişine ihtiyaç duyar.

## Sonraki adımlar

- [ ] Takip etmek istediğin 2-3 gerçek aramayı yaz (marka, model, yıl, km, bütçe, şehir)
- [ ] Elindeki bilgisayarın ekran kartını ve RAM'ini netleştir (yerel model boyutunu bu belirler)
- [ ] 100 ilanı elle etiketleyip yerel modelin açıklama çıkarma doğruluğunu ölç
- [ ] Faz 3 için öncelik sırasını seç: pazarlık asistanı, ekspertiz/tramer yorumlama, toplam sahip olma maliyeti, satıcı modu

Karar: sistem kişisel kullanım için, kapsamlı özelliklerle kurulacak. Bunun pratik kuralları: tek kullanıcı, kendi bilgisayarında çalışır, günde 1-2 tarama, ilan metni ve fotoğrafı başka yerde yayınlanmaz, kişisel veri saklanmaz. İleride başkalarına açmak istenirse önce hukuki görüş ve lisanslı veri gerekir.

## Kaynaklar

- [arabam.com Bireysel Üyelik Sözleşmesi](https://www.arabam.com/bireysel-uyelik-sozlesmesi), madde 6.2
- [arabam.com EİDS bilgilendirmesi](https://www.arabam.com/yardim/eids-bireysel)
- [Teknoblog: sahibinden.com fiyat geçmişi eklentisini engelliyor](https://www.teknoblog.com/sahibinden-com-fiyat-gecmisini-gosteren-eklentiyi-engelliyor) (24 Haziran 2024)
- [Alomaliye: Sahibinden soruşturması taahhütle sonlandırıldı](https://www.alomaliye.com/2026/01/15/sahibinden-as-hakkinda-yurutulen-sorusturma-sonlandirildi/) (15 Ocak 2026)
- [Apify: Sahibinden.com Car Scraper açıklaması](https://apify.com/rastriq/sahibinden-scraper) (bot engelleme ayrıntıları için)
- [InsiderLLM: Structured output with local LLMs](https://insiderllm.com/guides/structured-output-local-llms/) (Mayıs 2026 güncellemesi)
- [Tailscale Personal plan](https://tailscale.com/pricing?plan=personal)

sahibinden.com kullanım koşulları sayfası otomatik erişimle açılamadı; metni elle okunmalı.
