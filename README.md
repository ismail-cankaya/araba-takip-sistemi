# Araba Fiyat Takip

arabam.com ve sahibinden.com'daki araba ilanlarını kendi kriterlerime göre takip eden, fiyat geçmişini tutan kişisel bir sistem. Siteleri belirlediğiniz programa göre kendisi tarar, ilan açıklamalarını yerel yapay zekâyla analiz eder, adil piyasa değeri ve fırsat skoru hesaplar.

Ayrıntılı plan: [PLAN.md](PLAN.md) · Faz 1 tasarımı: [docs/superpowers/specs/2026-12-08-faz1-mvp-design.md](docs/superpowers/specs/2026-12-08-faz1-mvp-design.md) · Canlı doküman: https://claude.ai/artifact/TMPMAcaaCik8mPdjb9N4tY

## Nasıl çalışır

1. Arayüzde bir **arama** tanımlarsınız (marka, model, yıl, km, fiyat, yakıt, vites, il…). Sistem arabam.com linkini filtrelerden kendisi üretir. sahibinden.com'da filtreyi sitede kendiniz yapıp linki aramaya bir kez yapıştırırsınız.
2. **Otomatik tarama:** aramanın **Otomatik tarama** bölümünde program satırları eklersiniz: hangi günler, saat kaçta, hangi mod, hangi siteler (ör. "hafta içi 09:00 hızlı, iki site" + "Cumartesi 11:00 detaylı"). Sistem o saatlerde siteleri kendisi tarar; ekranınızda hiçbir şey açılmaz.
   - **Hızlı:** yalnızca sonuç sayfaları okunur (yeni ilan, fiyat değişimi).
   - **Detaylı:** ayrıca yeni, fiyatı değişen ve hiç analiz edilmemiş ilanlara tek tek girilir, açıklama yerel yapay zekâyla analiz edilir (hasar, tramer, boya, değişen, takas…). Kaç ilana girileceğini ve hangilerine girileceğini arama ayarından seçersiniz.
   - Her aramada **Şimdi tara: Hızlı / Detaylı** düğmeleri vardır. **Taramalar** sayfasında sırayı, çalışan taramanın ilerlemesini ve geçmişi görürsünüz.
   - Hız ve sınırlar **Ayarlar** sayfasında: sayfalar arası bekleme (varsayılan 20–40 sn), ilanlar arası bekleme (15–30 sn), aynı arama için en az 3 saat aralık, site başına günlük 40 sayfa ve 200 ilan detayı, 00:00–07:00 sessiz saatler. Bilgisayar programlı saatte kapalıysa açılınca son 12 saat içinde kaçan tarama bir kez yapılır.
3. **Doğrulama ve giriş:** sistem doğrulama kutularına tıklamaz, kendini gizlemez. Site doğrulama ya da giriş isterse tarama bekler ve telefonunuza bildirim gelir; **canlı görünümden** (http://127.0.0.1:6080/vnc.html) sayfayı kendiniz geçip Taramalar sayfasında **Devam** dersiniz. 30 dakika içinde geçilmezse o site atlanır. sahibinden.com için `.env`'e e-posta ve şifre yazarsanız giriş sayfası otomatik doldurulur (6 saatte en çok bir deneme; doğrulama kodu ya da hata çıkarsa yeniden denenmez, sizi bekler).
4. Sistem her ilanın fiyat geçmişini tutar. Arayüzde yeni ilanları, fiyatı düşenleri ve fiyat grafiğini görürsünüz. Her kayıttan sonra Telegram'a özet gider.
5. **Analiz (Faz 2):**
   - **Piyasa değeri ve fırsat:** aynı marka ve modelden en az 30 ilan biriktiğinde her ilana tahmini adil değer hesaplanır; listede "piyasa −%9" gibi rozet görünür, "Fırsat" sıralaması piyasanın en altındakileri öne alır. Çok ucuz ilanlarda "neden olabilir" uyarısı çıkar. Tahmin ilan fiyatlarına göredir, satış fiyatı değildir.
   - **Açıklama analizi:** ilgilendiğiniz ilanın sayfasını açıp eklentiye tıklayın, **Açıklamayı analiz et** deyin. Hasar/tramer, boyalı ve değişen parçalar, takas/acil/pazarlık bilgisi bilgisayarınızdaki yerel modelle (Ollama) çıkarılır. Açıklama metninin kendisi saklanmaz, telefon numaraları modele bile gitmez.
   - **Satıcıya sorulacaklar:** ilan detayında araca göre (LPG, yüksek km, tramer, fiyat düşüşü…) soru listesi. `.env`'e `ANTHROPIC_API_KEY` eklerseniz düğmeyle bulut modelinden araca özel ek sorular da istenebilir; buluta yalnızca araç özellikleri ve fiyat bilgisi gider.
   - **Piyasa sayfası:** model seçip haftalık medyan ilan fiyatını, yayındaki ilan sayısını ve tahmini yayında kalma süresini görürsünüz.
6. **Yıllık sahip olma maliyeti (Faz 3):** ilan detayında MTV (2026 tarifesi, motor hacmi ilan adından), yakıt (LPG'li araçta LPG + biraz benzin), trafik sigortası, kasko, bakım (yüksek km ve LPG bakımı dahil) ve muayene toplanır; aylık ve km başı maliyet gösterilir. Yıllık km'yi kartta değiştirebilirsiniz. Yakıt fiyatı, tüketim, sigorta ve bakım varsayımlarını **Maliyet** sayfasından kendi değerlerinizle güncelleyin; varsayılanlar tahminidir.
7. **Pazarlık:** ilan detayında açılış teklifi, hedef fiyat ve vazgeçme sınırı; gerekçeleri yayında kalma süresi, fiyat düşüşleri, açıklamadaki acil/pazarlık/tramer bilgisi ve piyasa değeridir.
8. **Tramer ve ekspertiz:** kendi aldığınız tramer sorgu sonucunu ya da ekspertiz raporu metnini ilan sayfasındaki kutuya yapıştırıp **Yorumla** deyin. Yerel model tutarları, parça durumlarını ve km'yi çıkarır; sistem yapısal parça işlemi, yüksek tramer oranı ve km farkı gibi uyarılar üretir. Plaka, şasi no ve telefon silinir, metnin kendisi saklanmaz.
9. **Aracımı satarsam:** kendi aracınızın modelini, yılını, km'sini ve isterseniz düşündüğünüz fiyatı girin; tahmini piyasa değeri, benzer ilanlar ve (yeterince kalkmış ilan biriktiğinde) tahmini yayında kalma süresi gösterilir.
10. **Ne zaman almalı:** Piyasa sayfasında modelin son 8 haftadaki fiyat eğilimi (ayda % değişim) ve yorum. En az 6 hafta, haftada en az 5 ilan gerekir; mevsimsellik için en az bir yıllık veri gerekir.

**Elle yol (eklenti):** isterseniz siteyi kendi Chrome'unuzda açıp eklentiye **Kaydet** diyerek de kayıt yapabilirsiniz. Eklenti yalnızca siz tıkladığınızda ve yalnızca ekranda açık olan sayfayı okur. Otomatik taramada da eklentide olduğu gibi satıcı adı, telefon, plaka, galeri adı ve ilan başlığı saklanmaz; açıklama metni analiz edilir ama kendisi saklanmaz.

**Bilmeniz gereken:** sahibinden.com 2024'te fiyat geçmişi eklentisi kullanan hesapların girişini engelledi; arabam.com sözleşmesi toplu veri çekmeyi yasaklıyor. Yavaş tarama ve günlük sınırlar riski azaltır ama sıfırlamaz. sahibinden için ana hesabınızı değil ayrı bir hesap kullanın. 9 Aralık 2026 denemesinde sahibinden konteynerdeki tarayıcıya "Gerçek kişi olduğunuzu doğrulayın" kutusu gösterdi; bu kutuyu her çıktığında canlı görünümden sizin işaretlemeniz gerekir.

## Kurulum (bir kez)

Gerekenler: Docker Desktop, Google Chrome (ya da Edge).

1. **Docker Desktop'ı otomatik başlat:** Docker Desktop → Settings → General → *Start Docker Desktop when you sign in to your computer* açık olsun.
2. **Ayar dosyası:** proje klasöründe `.env.example` dosyasını `.env` adıyla kopyalayın (Telegram kısmı sonra doldurulabilir).
3. **Sistemi başlat:** proje klasöründe

   ```
   docker compose up -d --build
   ```

   Dört servis açılır ve bilgisayar yeniden başlayınca kendiliğinden geri gelir:
   - Arayüz: http://127.0.0.1:3000 (aynı Wi-Fi'deki telefon vb. için `http://<bilgisayar-IP>:3000`, aşağıya bakın)
   - API: http://127.0.0.1:8000 (eklenti buraya gönderir)
   - Tarayıcı (otomatik tarama işçisi): ekranda görünmeyen bir Chromium; canlı görünüm http://127.0.0.1:6080/vnc.html (telefondan `http://<bilgisayar-IP>:6080/vnc.html`). Site oturumları `tarayici_profil` Docker biriminde saklanır.
   - Veritabanı: PostgreSQL, `127.0.0.1:5433` (bu bilgisayardaki diğer PostgreSQL 5432'yi kullandığı için)

   API ve veritabanı yalnızca bu bilgisayardan erişilebilir. Arayüz ve canlı görünüm aynı ağdaki cihazlara da açıktır;
   telefondan erişim için aşağıdaki "Telefondan erişim" bölümüne bakın.

4. **Eklentiyi yükle:**
   - Chrome'da `chrome://extensions` adresini açın, sağ üstten **Geliştirici modu**nu açın.
   - **Paketlenmemiş öğe yükle** → proje klasöründeki `extension` klasörünü seçin.
   - Araç çubuğundaki yapboz simgesinden **Araba Fiyat Takip - Kaydet**'i sabitleyin.

5. **Telegram botu (isteğe bağlı ama önerilir):**
   - Telegram'da **@BotFather**'a `/newbot` yazın, bota bir ad verin; verdiği **token**'ı `.env` içindeki `TELEGRAM_BOT_TOKEN=` satırına yazın.
   - Yeni botunuza Telegram'dan herhangi bir mesaj gönderin.
   - Tarayıcıda `https://api.telegram.org/bot<TOKEN>/getUpdates` adresini açın; yanıttaki `"chat":{"id": ...}` sayısını `TELEGRAM_CHAT_ID=` satırına yazın.
   - `docker compose up -d` ile API'yi yeniden başlatın.

6. **Yerel yapay zekâ (Ollama):** açıklama analizi için Windows'a [Ollama](https://ollama.com) kurulur (Docker dışında, ekran kartını doğrudan kullanır) ve model indirilir:

   ```
   winget install Ollama.Ollama
   ollama pull qwen2.5:7b
   ```

   Ollama oturum açınca kendiliğinden başlar (görev çubuğunda lama simgesi). API konteyneri ona `host.docker.internal:11434` üzerinden ulaşır. Ollama kapalıysa analiz yine çalışır ama yalnızca basit kurallarla yapılır; arayüz bunu belirtir. İlk analiz modelin yüklenmesi yüzünden 1 dakikayı bulabilir, sonrakiler birkaç saniyedir.

7. **sahibinden.com girişi (isteğe bağlı):** ayrı bir sahibinden hesabı açıp `.env` içine `SAHIBINDEN_EPOSTA=` ve `SAHIBINDEN_SIFRE=` yazın, `docker compose up -d` çalıştırın. Bilgiler yalnızca tarayıcı konteynerine verilir, veritabanına ve log'a yazılmaz. Yazmazsanız **Ayarlar → sahibinden'e giriş yap** düğmesine basıp canlı görünümden bir kez elle giriş yapabilirsiniz; oturum saklanır.

8. **Bulut AI (isteğe bağlı):** `.env` içindeki `ANTHROPIC_API_KEY=` satırına Anthropic API anahtarınızı yazıp `docker compose up -d` çalıştırın. Boş bırakılırsa yalnızca kural tabanlı sorular görünür. Her ilan için yalnızca düğmeye bastığınızda bir çağrı yapılır ve sonuç saklanır.

## Telefondan erişim

### Aynı Wi-Fi'den (ev ağı)

`docker compose up -d` sonrası arayüz aynı ağdaki cihazlardan bilgisayarın IP adresiyle açılır. Ayrı bir ayar gerekmez;
web API'ye kendi sunucusu üzerinden (`/api/...`) ulaştığı için API adresini değiştirmek de gerekmez.

1. Bilgisayarın IP adresini bulun (PowerShell):

   ```
   (Get-NetIPConfiguration | Where-Object IPv4DefaultGateway).IPv4Address.IPAddress
   ```

2. Telefonda `http://<bu-IP>:3000` adresini açın.
3. Açılmazsa Windows güvenlik duvarı engelliyordur. **Yönetici** PowerShell'de bir kez:

   ```
   Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
   New-NetFirewallRule -DisplayName "Araba Takip arayüzü (3000, 6080)" -Direction Inbound -Protocol TCP -LocalPort 3000,6080 -Profile Private -Action Allow
   ```

   İlk satır ev Wi-Fi'sini "Özel ağ" yapar (kafe gibi ortak ağlarda kapalı kalır), ikincisi arayüze (3000) ve canlı
   görünüme (6080) yalnız özel ağda izin verir.

Notlar:
- Arayüzde ve canlı görünümde giriş/şifre yoktur; aynı Wi-Fi'ye bağlı herkes açabilir. Canlı görünüm, sahibinden
  oturumu açık tarayıcıyı kullanmayı da sağlar. Yalnız bu bilgisayardan erişmek için `.env` içine
  `WEB_DINLEME_ADRESI=127.0.0.1` yazıp `docker compose up -d` çalıştırın.
- IP adresi modem tarafından değiştirilebilir; sabit kalması için modemde bu bilgisayara IP ayırın (DHCP rezervasyonu).
- Telegram ve günlük özet linkleri, arayüzü telefondan en son açtığınız adrese kendiliğinden gider (IP değişirse
  telefondan bir kez açmanız yeterli). `.env` içinde `WEB_BASE_URL`'ye 127.0.0.1 dışında bir adres yazarsanız hep o kullanılır.
- Arayüzdeki "Canlı görünüm" düğmeleri, arayüz hangi adresten açıldıysa canlı görünümü de oradan açar.
- Telefon bildirimleri ve "Ana ekrana ekle" HTTPS ister; düz `http://IP` adresinde çalışmaz. Bunlar için Tailscale yolunu kullanın.
- API (8000) ve veritabanı bilerek yalnız bu bilgisayara açıktır.

### Her yerden (PWA + Tailscale)

Servisler internete açılmaz. Ev dışından ve HTTPS ile erişmek için ücretsiz Tailscale kişisel planı önerilir:

1. Bilgisayara ve telefona [Tailscale](https://tailscale.com/download) kurup aynı hesapla giriş yapın.
2. Bilgisayarda (yönetici olmayan bir terminalde) arayüzü yalnızca kendi Tailscale ağınıza HTTPS ile açın:

   ```
   tailscale serve --bg 3000
   ```

   Komut `https://<bilgisayar-adı>.<ağ-adı>.ts.net` gibi bir adres verir. Bu adres yalnızca sizin Tailscale cihazlarınızdan açılır.
3. Telefonda bu adresi açın, tarayıcı menüsünden **Ana ekrana ekle** deyin; uygulama gibi açılır.

4. **Bildirimler (Telegram'sız da):** telefonda uygulamayı açıp **Kayıtlar** sayfasında **Bu cihazda bildirim al** deyin ve izin verin; Telegram'a giden mesajların aynısı (kayıt özeti, bakma zamanı) bildirim olarak gelir. **Deneme bildirimi** ile kontrol edin. iPhone'da bildirim için uygulama önce ana ekrana eklenmiş olmalı (iOS 16.4+). Bilgisayardaki tarayıcıda da 127.0.0.1 adresinde çalışır.
5. **Günlük özet:** her akşam 21:30'da (`GUNLUK_OZET_SAATI`) o gün kayıt yaptıysanız tek bir özet gelir: kaç yeni ilan, piyasanın %8+ altındakiler, fiyatı düşenler ve her biri için "tramer bilgisi yok, sorun" gibi uyarılar. Sayılar ilanlardan hesaplanır; sonuna yapay zekâ 2-3 cümlelik bir yorum ekler (anahtar varsa bulut modeli, yoksa Ollama). Yorumda ilanlarda olmayan bir sayı geçerse yorum atılır. Geçmiş özetler ve **Bugünün özetini oluştur** düğmesi **Özet** sayfasında.

Not: Tailscale adresini telefondan açtığınızda Telegram linkleri de kendiliğinden ona gider; sabitlemek için `.env` içindeki `WEB_BASE_URL`'ye bu adresi yazın.

## Günlük kullanım

Otomatik tarama açık aramalarda yapmanız gereken bir şey yok: bildirimlere ve **Ana sayfa**ya bakın. Ana sayfa yeni, fiyatı düşen ve piyasanın altındaki ilan sayılarını, son yeni ilanları, çalışan taramayı ve sıradaki programlı taramayı tek ekranda gösterir; sayılara dokununca **İlanlar** o filtreyle açılır. "Tarama sizi bekliyor" bildirimi gelirse canlı görünümü açıp doğrulamayı geçin ve **Taramalar** sayfasında **Devam** deyin.

Elle kayıt için:

1. Telegram'daki hatırlatmadaki ya da arayüzdeki **Aramalar** sayfasındaki "arabam.com'da aç" linkine tıklayın.
2. Sayfa açılınca eklenti simgesine tıklayın, aramanın doğru seçildiğini görün, **Kaydet** deyin.
3. İsterseniz sitede 2., 3. sayfaya geçip her birinde yine **Kaydet** deyin.
4. Arayüzdeki **İlanlar** sayfasında yeni ve fiyatı düşen ilanlara bakın. Beğendiklerinizi **Takip**, istemediklerinizi **İlgilenmiyorum** ile (nedenini seçerek) işaretleyin. İlgilenmiyorum işaretli ilanlar listede ve bildirimlerde görünmez.

İpucu: Arama çok sonuç döndürüyorsa (ör. 8.000 ilan) her gün yalnızca en yeni birkaç sayfayı kaydetmek yeterli; linkler en yeni ilan sırasıyla ve sayfa başına 50 ilanla açılır. Filtreyi daraltmak kapsamı artırır.

## Arayüz

Telefonda alttaki sekme çubuğu (Ana sayfa, İlanlar, Aramalar, Taramalar, Diğer), bilgisayarda soldaki menü kullanılır. Tema sistemin açık/koyu ayarını izler.

- **İlanlar:** arama kutusu (marka, model, ilan no), durum çipleri (Yeni, Fiyatı düşen, Fırsat), arama ve kaynak seçimi, sıralama. Telefonda kart listesi; bilgisayarda kart ya da tablo görünümü. Filtreler adres çubuğunda durur, link paylaşılabilir. Her ilanda kısa bir boya/değişen satırı vardır ("2 değişen · 3 boyalı · 8 bin TL tramer"); üzerine gelince (telefonda dokununca) parça parça ayrıntı açılır.
- **İlan detayı:** fotoğraf, fiyat ve piyasa göstergesi (yeşil bölge ucuz, kırmızı pahalı), açıklamadan çıkan bulgular, satıcıya sorulacaklar, ekspertiz/tramer raporu, aynı aracın diğer ilanları, fiyat geçmişi; Maliyet ve Pazarlık ayrı sekmelerde. Telefonda Takip / İlgilenmiyorum / Sitede aç altta sabit durur.
- **Aramalar:** arama kartları ve elle **Hızlı tara / Detaylı tara**. Arama formunda cümleyle anlatma, model, aralıklar, çoklu seçimler, site linkleri, otomatik tarama programı ve bildirim ayarları bulunur.
- **Taramalar:** çalışan ve sırada bekleyen işler (sizi bekleyen işte **Canlı görünümü aç** ve **Devam**), geçmiş taramalar.
- **Diğer:** Piyasa, Kayıtlar (bildirim ayarı ve eklenti kurulumu), Maliyet ayarları, Aracımı satarsam, Günlük özet, Tercihler, Ayarlar.

## Boya / değişen ve hasar tercihleri

- Bilgi iki yerden gelir: ilanın sitedeki boya/değişen bölümü (arabam.com ve sahibinden.com detay sayfası) ve ilan açıklaması. Detaylı tarama ikisini de okur; eklentide **Açıklamayı analiz et** de bölümü birlikte gönderir. Arama sonuç sayfalarında bu bilgi yoktur, yalnızca detay sayfası açılınca gelir.
- İkisi çelişirse **açıklama esas alınır**; fark ayrıntı kutusunda ve ilan detayında "Site ile açıklama farklı" diye gösterilir.
- Parçalar 13 standart ekspertiz parçasına eşlenir (kaput, tavan, bagaj, 4 çamurluk, 4 kapı, 2 tampon).
- **Ayarlar → Hasar tercihleri:** her parça için Fark etmez / Değişen olmasın / Boya da olmasın (lokal boya serbest), en çok değişen / boyalı sayısı, tramer üst sınırı, ağır hasar. Uymayan ilanlar ya kırmızı işaretlenir ya da listeden ve ana sayfadan gizlenir; gizlenenler için listede "N ilan gizlendi · Göster" yazar. Takip ettiğiniz ilanlar ve hasar bilgisi olmayan ilanlar hiç gizlenmez.

## Eklenti kontrol listesi (ilk denemede)

- [ ] arabam.com sonuç sayfasında eklenti "Sayfa 1 / N · 50 ilan · toplam …" gösteriyor
- [ ] Arama listesinde doğru arama seçili geliyor (link aramadan açıldıysa)
- [ ] Kaydet → "50 ilan okundu · 50 yeni …" (ilk kayıt)
- [ ] Arayüzde İlanlar sayfasında ilanlar görünüyor; aynı sayfayı tekrar kaydedince "0 yeni"
- [ ] sahibinden.com sonuç sayfasında Kaydet → ya ilanlar okunuyor ya da açık bir hata mesajı çıkıyor. Hata çıkarsa `backend/data/hata_sayfalari/` altına bir dosya düşer; ayrıştırıcı bu dosyaya bakılarak düzeltilir.
- [ ] Telegram'a "ilk kayıt: … ilan kaydedildi" mesajı geldi
- [ ] Kayıtlı bir ilanın sayfasını açıp eklentide **Açıklamayı analiz et** → hasar/tramer özeti görünüyor. arabam.com'da "Açıklama bulunamadı" derse açıklama metnini fareyle seçip eklentiyi yeniden açın (sayfa yapısı doğrulanamadı; bu durumu bildirin, seçici eklenir).

## Geliştirme

```
docker compose up -d db                  # test veritabanı da bu sunucuda (araba_test)
cd backend && uv sync && uv run pytest   # Python testleri
cd web && npm install && npm test && npm run lint && npm run build   # arayüz
```

Testler yalnızca elle yazılmış yapay örnekler kullanır; gerçek ilan verisi repoya girmez (`backend/data/` git dışıdır).

## Durum

- **Faz 1 (MVP):** yarı elle toplama, fiyat geçmişi, web arayüzü, Telegram hatırlatma ve özetleri.
- **Faz 2 (Analiz):** adil piyasa değeri ve fırsat skoru, açıklama analizi (Ollama, qwen2.5:7b), satıcıya sorulacaklar (kural + isteğe bağlı bulut AI), piyasa panosu, PWA. Kapı 2 (fiyat modeli ve açıklama çıkarımı yeterince doğru mu) gerçek veriyle ölçülmeli: birkaç haftalık kayıttan sonra 20-30 ilanın açıklama analizini kendi okumanızla karşılaştırın.
- **Faz 3 (Asistan):** toplam sahip olma maliyeti, pazarlık asistanı, tramer/ekspertiz yorumlama, satıcı modu, fiyat eğilimi ("ne zaman almalı"). Mevsimsellik bir yıllık veri biriktiğinde eklenebilir.
- **Serbest metinle arama:** Yeni arama formundaki **Cümleyle anlat** alanına "2018 sonrası, dizel Passat, 150 bin km altı, 1,5 milyon altı" gibi yazıp **Filtrelere çevir** deyin; filtreler doldurulur, siz kontrol edip kaydedersiniz. Kural tabanlı çeviri yapılır, model yalnızca eksik alanları doldurur (bilinmeyen marka/il ve metinde olmayan sayı alınmaz). "Boyasız", "değişensiz", "en fazla 2 değişen", "kaput değişen olmasın", "tramer 20 bin altı", "ağır hasar kayıtlı olmasın" gibi istekler arama filtresi değil, hasar tercihi olarak önerilir: formda **Hasar tercihlerine ekle** derseniz tüm aramalara uygulanan hasar tercihlerinize eklenir (Ayarlar). "Ekspertizli", "garantili" gibi istekler çevrilemez.
- **Kararlardan öğrenme:** İlan sayfasında **İlgilenmiyorum** derken neden seçebilirsiniz (pahalı, km yüksek, hasarlı, renk, konum, satıcı tipi, satılmış). Aynı nedenle en az 2 kez reddettiğiniz değerler kurala dönüşür: kurala uymayan yeni ilanlar bildirimde tek tek yazılmaz, listede "tercihinize uymuyor" diye işaretlenir. En az 3 takip edilen ve 3 reddedilen ilan olunca listede uygunluk puanı ve **Bana uygun** sıralaması açılır. **Tercihler** sayfasında kuralları görür ve sıfırlarsınız. "Aradım, satılmış" işareti satıcı modunda kullanılır.
- **Aynı araç:** silinip yeniden yayınlanan ya da iki sitede duran aynı araç kesin kuralla (aynı marka/model/yıl/yakıt/vites/il, km farkı ≤ 1.000, renk/ilçe çelişmiyor, aynı sitedeyse aynı anda yayında değil) tek araca bağlanır. Fiyat geçmişi birleşir, "yeni ilan" yerine "yeniden yayınlanan" diye bildirilir, takip/ilgilenmiyorum işareti devralınır, piyasa modeli aracı bir kez sayar. Kesin olmayan benzerler ilan sayfasında "Aynı araç olabilir" diye önerilir; yanlış birleşeni **Aynı araç değil** ile ayırabilirsiniz.
- **Günlük özet:** PLAN.md'deki "gelişmiş AI rapor" adımı; kural tabanlı özet + sayı denetimli model yorumu.
- **Faz 4 (Genişleme):** web push bildirimi. Ayrı mobil uygulama yapılmadı (PWA aynı işi görüyor); ek ilan siteleri, sayfa yapısı sizinle birlikte gerçek sayfada doğrulanarak eklenmeli.
- **Otomatik tarama:** Docker içinde sanal ekranlı normal Chromium (gizleme yok), hızlı/detaylı mod, arama başına program, kaçan tarama, günlük sınırlar, canlı görünüm, sahibinden otomatik girişi. arabam.com gerçek sitede doğrulandı (liste + açıklama analizi). sahibinden.com'da konteynerden Cloudflare doğrulama kutusu çıkıyor; giriş formu, açıklama kutusu ve sayfalama gerçek sayfada henüz doğrulanmadı. Sürekli engellenirse sahibinden için Windows'ta ayrı bir Chrome profiliyle çalışan yol ayrıca tasarlanacak. Tasarım: [docs/superpowers/specs/2026-12-09-otomatik-tarama-design.md](docs/superpowers/specs/2026-12-09-otomatik-tarama-design.md).
