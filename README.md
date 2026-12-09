# Araba Fiyat Takip

arabam.com ve sahibinden.com'daki araba ilanlarını kendi kriterlerime göre takip eden, fiyat geçmişini tutan kişisel bir sistem. İleride adil piyasa değeri ve fırsat skoru da hesaplayacak (Faz 2).

Ayrıntılı plan: [PLAN.md](PLAN.md) · Faz 1 tasarımı: [docs/superpowers/specs/2026-12-08-faz1-mvp-design.md](docs/superpowers/specs/2026-12-08-faz1-mvp-design.md) · Canlı doküman: https://claude.ai/artifact/TMPMAcaaCik8mPdjb9N4tY

## Nasıl çalışır

İki site de otomatik erişimi doğrulama ekranıyla engelliyor ve sistem bu engelleri aşmaya çalışmıyor. Bu yüzden toplama **yarı elle** yapılır:

1. Arayüzde bir **arama** tanımlarsınız (marka, model, yıl, km, fiyat, yakıt, vites, il…). Sistem arabam.com linkini filtrelerden kendisi üretir. sahibinden.com'da filtreyi sitede kendiniz yapıp linki aramaya yapıştırırsınız.
2. Belirlediğiniz saatlerde (varsayılan 09:00 ve 20:00) Telegram'a **"bakma zamanı"** mesajı gelir; mesajda arama linkleri vardır.
3. Linki kendi Chrome'unuzda açar, tarayıcı eklentisine tıklayıp **Kaydet** dersiniz. Ekrandaki sonuç sayfası sisteme kaydedilir: "50 ilan okundu · 7 yeni · 2 fiyat düştü".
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

Eklenti yalnızca siz tıkladığınızda ve yalnızca ekranda açık olan sayfayı okur. Kendi başına sayfa açmaz, tıklamaz, arka planda istek atmaz. Satıcı adı, telefon, plaka, galeri adı ve ilan başlığı saklanmaz.

## Kurulum (bir kez)

Gerekenler: Docker Desktop, Google Chrome (ya da Edge).

1. **Docker Desktop'ı otomatik başlat:** Docker Desktop → Settings → General → *Start Docker Desktop when you sign in to your computer* açık olsun.
2. **Ayar dosyası:** proje klasöründe `.env.example` dosyasını `.env` adıyla kopyalayın (Telegram kısmı sonra doldurulabilir).
3. **Sistemi başlat:** proje klasöründe

   ```
   docker compose up -d --build
   ```

   Üç servis açılır ve bilgisayar yeniden başlayınca kendiliğinden geri gelir:
   - Arayüz: http://127.0.0.1:3000
   - API: http://127.0.0.1:8000 (eklenti buraya gönderir)
   - Veritabanı: PostgreSQL, `127.0.0.1:5433` (bu bilgisayardaki diğer PostgreSQL 5432'yi kullandığı için)

   Servisler yalnızca bu bilgisayardan erişilebilir. Telefondan erişim için aşağıdaki "Telefondan erişim" bölümüne bakın.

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

7. **Bulut AI (isteğe bağlı):** `.env` içindeki `ANTHROPIC_API_KEY=` satırına Anthropic API anahtarınızı yazıp `docker compose up -d` çalıştırın. Boş bırakılırsa yalnızca kural tabanlı sorular görünür. Her ilan için yalnızca düğmeye bastığınızda bir çağrı yapılır ve sonuç saklanır.

## Telefondan erişim (PWA + Tailscale)

Servisler internete açılmaz. Telefondan erişmek için ücretsiz Tailscale kişisel planı önerilir:

1. Bilgisayara ve telefona [Tailscale](https://tailscale.com/download) kurup aynı hesapla giriş yapın.
2. Bilgisayarda (yönetici olmayan bir terminalde) arayüzü yalnızca kendi Tailscale ağınıza HTTPS ile açın:

   ```
   tailscale serve --bg 3000
   ```

   Komut `https://<bilgisayar-adı>.<ağ-adı>.ts.net` gibi bir adres verir. Bu adres yalnızca sizin Tailscale cihazlarınızdan açılır.
3. Telefonda bu adresi açın, tarayıcı menüsünden **Ana ekrana ekle** deyin; uygulama gibi açılır.

4. **Bildirimler (Telegram'sız da):** telefonda uygulamayı açıp **Kayıtlar** sayfasında **Bu cihazda bildirim al** deyin ve izin verin; Telegram'a giden mesajların aynısı (kayıt özeti, bakma zamanı) bildirim olarak gelir. **Deneme bildirimi** ile kontrol edin. iPhone'da bildirim için uygulama önce ana ekrana eklenmiş olmalı (iOS 16.4+). Bilgisayardaki tarayıcıda da 127.0.0.1 adresinde çalışır.
5. **Günlük özet:** her akşam 21:30'da (`GUNLUK_OZET_SAATI`) o gün kayıt yaptıysanız tek bir özet gelir: kaç yeni ilan, piyasanın %8+ altındakiler, fiyatı düşenler ve her biri için "tramer bilgisi yok, sorun" gibi uyarılar. Sayılar ilanlardan hesaplanır; sonuna yapay zekâ 2-3 cümlelik bir yorum ekler (anahtar varsa bulut modeli, yoksa Ollama). Yorumda ilanlarda olmayan bir sayı geçerse yorum atılır. Geçmiş özetler ve **Bugünün özetini oluştur** düğmesi **Özet** sayfasında.

Not: Telegram mesajlarındaki linklerin telefonda da açılması için `.env` içindeki `WEB_BASE_URL`'yi bu adresle değiştirebilirsiniz.

## Günlük kullanım

1. Telegram'daki hatırlatmadaki ya da arayüzdeki **Aramalar** sayfasındaki "arabam.com'da aç" linkine tıklayın.
2. Sayfa açılınca eklenti simgesine tıklayın, aramanın doğru seçildiğini görün, **Kaydet** deyin.
3. İsterseniz sitede 2., 3. sayfaya geçip her birinde yine **Kaydet** deyin.
4. Arayüzdeki **İlanlar** sayfasında yeni ve fiyatı düşen ilanlara bakın. Beğendiklerinizi **Takip**, istemediklerinizi **✕ (ilgilenmiyorum)** ile işaretleyin. İlgilenmiyorum işaretli ilanlar listede ve bildirimlerde görünmez.

İpucu: Arama çok sonuç döndürüyorsa (ör. 8.000 ilan) her gün yalnızca en yeni birkaç sayfayı kaydetmek yeterli; linkler en yeni ilan sırasıyla ve sayfa başına 50 ilanla açılır. Filtreyi daraltmak kapsamı artırır.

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
cd web && npm install && npm run build   # arayüz
```

Testler yalnızca elle yazılmış yapay örnekler kullanır; gerçek ilan verisi repoya girmez (`backend/data/` git dışıdır).

## Durum

- **Faz 1 (MVP):** yarı elle toplama, fiyat geçmişi, web arayüzü, Telegram hatırlatma ve özetleri.
- **Faz 2 (Analiz):** adil piyasa değeri ve fırsat skoru, açıklama analizi (Ollama, qwen2.5:7b), satıcıya sorulacaklar (kural + isteğe bağlı bulut AI), piyasa panosu, PWA. Kapı 2 (fiyat modeli ve açıklama çıkarımı yeterince doğru mu) gerçek veriyle ölçülmeli: birkaç haftalık kayıttan sonra 20-30 ilanın açıklama analizini kendi okumanızla karşılaştırın.
- **Faz 3 (Asistan):** toplam sahip olma maliyeti, pazarlık asistanı, tramer/ekspertiz yorumlama, satıcı modu, fiyat eğilimi ("ne zaman almalı"). Mevsimsellik bir yıllık veri biriktiğinde eklenebilir.
- **Serbest metinle arama:** Yeni arama formundaki **Cümleyle anlat** alanına "2018 sonrası, dizel Passat, 150 bin km altı, 1,5 milyon altı" gibi yazıp **Filtrelere çevir** deyin; filtreler doldurulur, siz kontrol edip kaydedersiniz. Kural tabanlı çeviri yapılır, model yalnızca eksik alanları doldurur (bilinmeyen marka/il ve metinde olmayan sayı alınmaz). "Boyasız", "hasarsız" gibi istekler filtreye çevrilemez; açıklama ve tramerden kontrol edilir.
- **Kararlardan öğrenme:** İlan sayfasında **İlgilenmiyorum** derken neden seçebilirsiniz (pahalı, km yüksek, hasarlı, renk, konum, satıcı tipi, satılmış). Aynı nedenle en az 2 kez reddettiğiniz değerler kurala dönüşür: kurala uymayan yeni ilanlar bildirimde tek tek yazılmaz, listede "tercihinize uymuyor" diye işaretlenir. En az 3 takip edilen ve 3 reddedilen ilan olunca listede uygunluk puanı ve **Bana uygun** sıralaması açılır. **Tercihler** sayfasında kuralları görür ve sıfırlarsınız. "Aradım, satılmış" işareti satıcı modunda kullanılır.
- **Aynı araç:** silinip yeniden yayınlanan ya da iki sitede duran aynı araç kesin kuralla (aynı marka/model/yıl/yakıt/vites/il, km farkı ≤ 1.000, renk/ilçe çelişmiyor, aynı sitedeyse aynı anda yayında değil) tek araca bağlanır. Fiyat geçmişi birleşir, "yeni ilan" yerine "yeniden yayınlanan" diye bildirilir, takip/ilgilenmiyorum işareti devralınır, piyasa modeli aracı bir kez sayar. Kesin olmayan benzerler ilan sayfasında "Aynı araç olabilir" diye önerilir; yanlış birleşeni **Aynı araç değil** ile ayırabilirsiniz.
- **Günlük özet:** PLAN.md'deki "gelişmiş AI rapor" adımı; kural tabanlı özet + sayı denetimli model yorumu.
- **Faz 4 (Genişleme):** web push bildirimi. Ayrı mobil uygulama yapılmadı (PWA aynı işi görüyor); ek ilan siteleri, sayfa yapısı sizinle birlikte gerçek sayfada doğrulanarak eklenmeli.
- Otomatik zamanlanmış tarama, bir site görünmez tarayıcıya izin verirse eklenebilir; doğrulamayı aşacak bir yöntem kullanılmayacak.
