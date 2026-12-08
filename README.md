# Araba Fiyat Takip

arabam.com ve sahibinden.com'daki araba ilanlarını kendi kriterlerime göre takip eden, fiyat geçmişini tutan kişisel bir sistem. İleride adil piyasa değeri ve fırsat skoru da hesaplayacak (Faz 2).

Ayrıntılı plan: [PLAN.md](PLAN.md) · Faz 1 tasarımı: [docs/superpowers/specs/2026-12-08-faz1-mvp-design.md](docs/superpowers/specs/2026-12-08-faz1-mvp-design.md) · Canlı doküman: https://claude.ai/artifact/TMPMAcaaCik8mPdjb9N4tY

## Nasıl çalışır

İki site de otomatik erişimi doğrulama ekranıyla engelliyor ve sistem bu engelleri aşmaya çalışmıyor. Bu yüzden toplama **yarı elle** yapılır:

1. Arayüzde bir **arama** tanımlarsınız (marka, model, yıl, km, fiyat, yakıt, vites, il…). Sistem arabam.com linkini filtrelerden kendisi üretir. sahibinden.com'da filtreyi sitede kendiniz yapıp linki aramaya yapıştırırsınız.
2. Belirlediğiniz saatlerde (varsayılan 09:00 ve 20:00) Telegram'a **"bakma zamanı"** mesajı gelir; mesajda arama linkleri vardır.
3. Linki kendi Chrome'unuzda açar, tarayıcı eklentisine tıklayıp **Kaydet** dersiniz. Ekrandaki sonuç sayfası sisteme kaydedilir: "50 ilan okundu · 7 yeni · 2 fiyat düştü".
4. Sistem her ilanın fiyat geçmişini tutar. Arayüzde yeni ilanları, fiyatı düşenleri ve fiyat grafiğini görürsünüz. Her kayıttan sonra Telegram'a özet gider.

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

   Servisler yalnızca bu bilgisayardan erişilebilir. Telefondan erişim Faz 2'de Tailscale ile gelecek.

4. **Eklentiyi yükle:**
   - Chrome'da `chrome://extensions` adresini açın, sağ üstten **Geliştirici modu**nu açın.
   - **Paketlenmemiş öğe yükle** → proje klasöründeki `extension` klasörünü seçin.
   - Araç çubuğundaki yapboz simgesinden **Araba Fiyat Takip - Kaydet**'i sabitleyin.

5. **Telegram botu (isteğe bağlı ama önerilir):**
   - Telegram'da **@BotFather**'a `/newbot` yazın, bota bir ad verin; verdiği **token**'ı `.env` içindeki `TELEGRAM_BOT_TOKEN=` satırına yazın.
   - Yeni botunuza Telegram'dan herhangi bir mesaj gönderin.
   - Tarayıcıda `https://api.telegram.org/bot<TOKEN>/getUpdates` adresini açın; yanıttaki `"chat":{"id": ...}` sayısını `TELEGRAM_CHAT_ID=` satırına yazın.
   - `docker compose up -d` ile API'yi yeniden başlatın.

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

## Geliştirme

```
docker compose up -d db                  # test veritabanı da bu sunucuda (araba_test)
cd backend && uv sync && uv run pytest   # Python testleri
cd web && npm install && npm run build   # arayüz
```

Testler yalnızca elle yazılmış yapay örnekler kullanır; gerçek ilan verisi repoya girmez (`backend/data/` git dışıdır).

## Durum

- **Faz 1 (MVP):** yarı elle toplama, fiyat geçmişi, web arayüzü, Telegram hatırlatma ve özetleri. Kod tamam; iki haftalık veri birikimi (Kapı 1) bekleniyor.
- **Sonra:** adil fiyat ve fırsat skoru, açıklama analizi (yerel LLM, Ollama Windows'a yerel kurulacak), PWA + Tailscale (Faz 2).
- Otomatik zamanlanmış tarama, bir site görünmez tarayıcıya izin verirse eklenebilir; doğrulamayı aşacak bir yöntem kullanılmayacak.
