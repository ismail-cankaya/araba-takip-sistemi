# Faz 1 (MVP) Tasarımı

8 Aralık 2026 · Üst plan: [PLAN.md](../../../PLAN.md)

## Amaç ve neden

İsmail araba arıyor ve her gün birkaç siteyi aynı filtrelerle tek tek açmak istemiyor. Faz 1'in işi, kendi tanımladığı aramaları her gün iki siteden (arabam.com, sahibinden.com) toplamak, fiyat geçmişini biriktirmek ve önemli değişiklikleri (yeni ilan, fiyat düşüşü) Telegram'dan haber vermek. Faz 2'deki adil fiyat ve fırsat skoru, burada biriken birkaç haftalık fiyat geçmişine dayanır; bu yüzden Faz 1'in asıl başarı ölçütü **kararlı ve doğru veri birikmesi**dir (PLAN.md Kapı 1: en az iki haftalık geçmiş, kararlı toplama).

İlk gerçek (test) araması: **benzin + LPG, en çok 500.000 TL, en çok 220.000 km**, marka/model serbest. Kullanıcı "az sorun çıkaran araba" arıyor ama bu yargıyı sistem değil kendisi yapacak.

## Hedefler

- Kullanıcı **tüm filtreleri kendisi** tanımlar, ilk sürümden itibaren. Sistem hazır model listesi veya güvenilirlik yargısı dayatmaz.
- Birden çok arama tanımlanabilir; her arama hangi kaynaklarda çalışacağını ve hangi saatlerde taranacağını kendisi taşır.
- Otomatik tarama (varsayılan 09:00 ve 20:00, İstanbul saati) + web arayüzünden "Şimdi tara".
- Her ilanın fiyat geçmişi, ilk/son görülme tarihi, kaç gündür yayında olduğu.
- Telegram: yeni eşleşen ilan, fiyat düşüşü, kaynak bozuldu/engellendi.
- Basit web arayüzü: arama tanımlama, ilan listesi, ilan detayı ve fiyat grafiği, tarama geçmişi.
- Her şey Docker Compose ile tek komutla ayağa kalkar.

## Hedef olmayanlar (Faz 1'de yok)

- Adil fiyat, fırsat skoru, açıklama analizi, yerel LLM (Ollama) → Faz 2.
- Aynı aracın iki sitedeki ilanlarını birleştirme (`araclar` tablosu) → Faz 2. Faz 1'de her ilan kendi kaynağında tekildir (kaynak + kaynak ilan no).
- PWA, Tailscale ile dış erişim → Faz 2. Faz 1'de telefona bilgi Telegram'dan gider.
- Kullanıcı girişi/kimlik doğrulama: tek kullanıcı, servisler sadece bilgisayarın kendisine (127.0.0.1) açılır.
- sahibinden.com ilanlarını elle link yapıştırarak takip etme (önceki C seçeneği). sahibinden engellerse yeniden konuşulur.

## Vazgeçilmez kurallar (anti-hedefler)

Bunlardan biri bozulursa sistem "çalışsa" bile başarısızdır:

- **Bot engeli aşılmaz.** Gizlenme eklentisi (stealth), sahte tarayıcı kimliği, CAPTCHA çözücü, proxy/IP değiştirme kullanılmaz. Doğrulama ekranı, giriş duvarı, HTTP 403/429 görülürse o kaynakta tarama durur ve kullanıcıya bildirilir.
- **İnsan hızı.** Sayfalar arasında 5-15 sn rastgele bekleme; arama başına sayfa sınırı (varsayılan 3, en çok 10); aynı arama en erken 3 saatte bir taranır (manuel dahil); taramalar sırayla, aynı anda tek tarayıcı sekmesiyle çalışır.
- **Kişisel veri saklanmaz.** Satıcı adı, telefon, plaka, galeri adı hiç okunmaz/kaydedilmez. Satıcı tipi (galeri / sahibinden / yetkili bayi) saklanabilir.
- **İçerik yeniden yayınlanmaz.** İlan metni ve fotoğrafı hiçbir yerde yayınlanmaz, başka bir servise gönderilmez; arayüz kaynağa link verir. Faz 1'de açıklama metni okunmaz (Faz 2'deki yerel analiz için yerelde saklanması bu kurala aykırı değil). Küçük resim yalnızca kaynağın kendi adresinden gösterilir (URL saklanır, dosya indirilmez).
- **Sessiz hata yok.** Bir kaynak boş veya bozuk veri döndürürse bu bir hata olarak kaydedilir ve bildirilir; "0 ilan bulundu" ile "okuyamadım" asla karışmaz.

## Yaklaşımlar ve verilen kararlar

**Kaynaklar.** Üç yol konuşuldu: (A) sadece arabam.com ile başlamak, (B) ikisini birlikte, (C) sahibinden için elle link ekleme. **Kullanıcı B'yi seçti.** Risk: sahibinden.com Cloudflare doğrulaması ve giriş duvarı kullanıyor; kurallara uyan bir okuyucu ilk gün engellenebilir. Bu durumda sistem bunu açıkça raporlar, kaynağı otomatik taramadan çıkarır ve arabam.com tarafı etkilenmeden çalışmaya devam eder.

**Çalıştırma.** Kullanıcı Docker'ı tercih etti. PostgreSQL, Python servisi ve Next.js arayüzü Docker Compose içinde. İstisna: Faz 2'deki Ollama, ekran kartına (RTX 3070 Ti, 8 GB) doğrudan erişmesi için Windows'a yerel kurulacak; Faz 1'i etkilemez. Docker Desktop'ın "oturum açılınca başla" ayarı açık olmalı.

**Arama kapsamı.** Üç yol konuşuldu: güvenilir modellerden hazır kısa liste, tüm markalarda geniş arama + sistemin güvenilirlik puanı, ya da tamamen kullanıcı tanımlı filtreler. **Kullanıcı filtrelerin tamamını kendisi yapmak istiyor.** Sonuç: sistem filtre dayatmaz; geniş bir arama çok sonuç döndürürse en yeni ilanlardan sayfa sınırı kadarı okunur ve arayüz bunu açıkça gösterir ("bu arama 2.300 sonuç döndürüyor, ilk 3 sayfa (~60 ilan) okunuyor; filtreyi daraltmak kapsamı artırır").

## Mimari

```
docker compose
├── db   : PostgreSQL 17            (veri hacmi: kalıcı volume)
├── api  : Python 3.12 tek süreç    (FastAPI + zamanlayıcı + tarama kuyruğu + Playwright/Chromium)
└── web  : Next.js (TypeScript)     (sadece api'yi çağırır)
```

Python servisi tek süreçtir: API istekleri, zamanlayıcı ve tarama işçisi aynı süreçte, tarama işi arka planda çalışır. Tarama kuyruğu veritabanındadır (`taramalar` tablosu, durum alanı), böylece servis yeniden başlarsa yarım kalan tarama "hata: yarıda kaldı" olarak kapanır ve kuyruk kaybolmaz.

Teknolojiler: FastAPI, SQLAlchemy 2 + Alembic (göç), psycopg 3, APScheduler (cron tetikleyici), Playwright (Python, Chromium), httpx (Telegram), pytest. Bağımlılık yönetimi uv. Web: Next.js App Router, grafik için Recharts.

Repo düzeni:

```
backend/   Python servisi (app/, adapters/, tests/)
web/       Next.js arayüzü
docs/      tasarım ve plan dokümanları
docker-compose.yml, .env.example
```

## Arama tanımı (kullanıcının filtreleri)

Bir arama şunları taşır; hepsi isteğe bağlı, boş bırakılan filtre uygulanmaz:

- ad
- marka (çoklu), model (çoklu, markaya bağlı)
- yıl min/maks, km min/maks, fiyat min/maks (TL)
- yakıt (çoklu: benzin, dizel, benzin+LPG, hibrit, elektrik), vites (çoklu: manuel, otomatik, yarı otomatik)
- kasa tipi (çoklu), renk (çoklu)
- il (çoklu)
- satıcı tipi (çoklu: sahibinden, galeri, yetkili bayi)
- kaynaklar (arabam, sahibinden), sayfa sınırı (1-10, varsayılan 3)
- tarama saatleri (varsayılan 09:00, 20:00), bildirim açık/kapalı, aktif/pasif

**Filtrelerin siteye çevrilmesi.** Her kaynak adaptörü filtreleri sitenin arama adresine (URL parametresi/yol) çevirir. Sitenin desteklemediği filtreler okunduktan sonra yerelde uygulanır. Adaptör, hangi filtrenin sitede hangisinin yerelde uygulandığını bildirir ve arayüzde arama sayfasında gösterilir (yerelde uygulanan filtre, sayfa sınırı yüzünden kapsamı daraltır, kullanıcı bunu bilmeli). Sonuçlar her zaman sitenin "en yeni ilan" sıralamasıyla okunur.

**Marka/model listesi.** Seçim listeleri her kaynağın kendi marka/model ağacından gelir (adaptör bunu sağlar, günde en çok bir kez çekilip önbelleğe alınır). İki sitenin adları normalleştirilmiş bir anahtarla eşlenir (küçük harf, Türkçe karakter sadeleştirme, boşluk/tire birleştirme); eşlenemeyen bir model sadece bulunduğu kaynakta aranır ve arayüzde belirtilir.

## Veri modeli

- `aramalar`: yukarıdaki alanlar; filtreler `jsonb`, ayrıca oluşturma/güncelleme zamanı.
- `ilanlar`: kaynak, kaynak_ilan_no (kaynak ile birlikte tekil), url, başlık, marka, model, seri/paket, yıl, km, yakıt, vites, kasa tipi, renk, il, ilçe, satıcı tipi, küçük resim url'si, ilan tarihi (sitede yazıyorsa), ilk_gorulme, son_gorulme, son_fiyat, durum (aktif / yayından kalktı), kullanıcı işaretleri: takip (bool), ilgilenmiyorum (bool), not (metin).
- `fiyat_goruntuleri`: ilan, zaman, fiyat. İlk görülmede ve fiyat her değiştiğinde bir satır yazılır (görülmeye devam ettiği günler `son_gorulme`'den çıkar).
- `arama_ilan`: hangi aramanın hangi ilanı ilk ne zaman eşleştirdiği (bildirimlerin arama bazında yapılması için).
- `taramalar`: arama, kaynak, tetik (otomatik / manuel / telafi), durum (kuyrukta / çalışıyor / bitti / hata), başlangıç, bitiş, sitenin bildirdiği toplam sonuç sayısı, okunan sayfa, okunan ilan, yeni, fiyatı değişen, hata türü (engellendi / yapı değişti / ağ / yarıda kaldı / diğer), hata mesajı.
- `kaynak_durumu`: kaynak, durum (çalışıyor / engellendi / bozuk / kullanıcı kapattı), son başarılı tarama, ardışık hata sayısı.

Normalleştirme: km ve fiyat tam sayı; yalnızca TL fiyatlı ilanlar alınır (döviz/kapora ilanları atlanır ve sayısı taramaya yazılır); yakıt, vites, kasa tipi, il sabit değer listelerine çevrilir; marka/model normalleştirilmiş anahtarla saklanır, sitedeki ham ad da tutulur.

## Tarama akışı

1. Tetik gelir (zamanlayıcı, "Şimdi tara" ya da telafi). 3 saat kuralı ihlal ediliyorsa manuel istek reddedilir ve kalan süre döndürülür.
2. Arama, seçili her kaynak için ayrı bir `taramalar` kaydı olarak kuyruğa girer. İşçi kuyruğu sırayla işler.
3. Adaptör arama adresini kurar, sonuç sayfalarını sayfa sınırına kadar okur, her sayfa arasında 5-15 sn bekler.
4. Her sayfada **sağlık kontrolü:**
   - Doğrulama ekranı / giriş yönlendirmesi / 403 / 429 → `engellendi`, kaynak taraması durur.
   - Site sonuç var diyor ama sayfadan 0 ilan okunduysa, ya da okunan ilanların %20'sinden fazlasında zorunlu alan (fiyat, km, yıl, ilan no) eksikse → `yapı değişti`. Hatanın olduğu sayfanın HTML'i yerelde `backend/data/hata_sayfalari/` altına kaydedilir (seçici onarımı için; 14 gün sonra silinir, repoya girmez).
5. Okunan ilanlar normalleştirilir, yerel filtreler uygulanır, `ilanlar`'a eklenir/güncellenir; fiyat değiştiyse `fiyat_goruntuleri`'ne satır yazılır.
6. **Takip edilen ilanların kontrolü:** kullanıcının "takip et" dediği ilanlar, sonuç sayfalarında görünmeseler bile günde bir kez kendi sayfalarından kontrol edilir (kaynak başına günde en çok 20 ilan, aynı bekleme kurallarıyla). Sayfa kaldırılmışsa ilan `yayından kalktı` olur. Takip edilmeyen ilanlar için "görünmedi" bilgisi yayından kalkma sayılmaz, çünkü sadece ilk sayfalar okunuyor.
7. Tarama kaydı kapanır, bildirimler gönderilir.

**Engelleme sonrası davranış.** Bir kaynak arka arkaya 2 kez `engellendi` olursa `kaynak_durumu` engellendi olur ve otomatik taramalar o kaynağı atlar; kullanıcı arayüzden "Yeniden dene" diyene kadar denenmez. Bu, engellenen siteye tekrar tekrar gitmeyi önler.

**Zamanlama.** Her aramanın saatleri için APScheduler cron işi kurulur, her çalışmaya 0-15 dk rastgele gecikme eklenir. Servis açılırken her aktif arama için en son planlanan saatten sonra başarılı bir otomatik tarama yoksa bir kez `telafi` taraması kuyruğa girer (kaçan birden çok saat için tek tarama).

## Bildirimler (Telegram)

Bot token ve sohbet kimliği `.env` dosyasında. Bildirim arama bazındadır ve tarama başına tek mesajda toplanır (spam olmasın):

- **Yeni ilanlar:** aramaya ilk kez eşleşen ilanlar; en çok 10 tanesi satır satır (marka model, yıl, km, fiyat, il, link), fazlası "ve 14 ilan daha" + arayüz linki.
- **Fiyat düşüşü:** aramaya eşleşen ve fiyatı düşen ilanlar: eski → yeni fiyat, yüzde.
- **Kaynak sorunu:** engellendi / yapı değişti / yarıda kaldı; ayrı ve hemen.
- Bir aramanın **ilk taraması** yeni ilan bildirimi yapmaz (yüzlerce ilan olur); sadece "ilk tarama: 58 ilan kaydedildi" özeti gider.
- "İlgilenmiyorum" işaretli ilanlar bildirim üretmez.
- Telegram ayarlanmamışsa sistem çalışmaya devam eder, bildirimler sadece arayüzdeki tarama kayıtlarında görünür.

## Web arayüzü

Türkçe, masaüstü öncelikli ama telefonda da okunur (tam PWA Faz 2'de).

1. **Aramalar:** liste (ad, özet filtreler, son tarama durumu, sonraki tarama saati), oluştur/düzenle formu (tüm filtreler), "Şimdi tara" düğmesi (3 saat kuralı engelliyorsa düğme pasif ve kalan süreyi gösterir), site/yerel filtre bilgisi ve kapsam uyarısı.
2. **İlanlar:** arama seçimi, sıralama (en yeni, fiyat, km, yıl, en çok düşen), ek süzme (kaynak, sadece takip edilenler, ilgilenmiyorum'ları gizle varsayılan açık). Her satırda: küçük resim, marka model seri, yıl, km, fiyat, il, kaynak, "yeni" ve "fiyat düştü %x" rozetleri, yayında gün, takip et / ilgilenmiyorum düğmeleri.
3. **İlan detayı:** tüm alanlar, fiyat geçmişi grafiği, ilk/son görülme, kaynağa link, not alanı.
4. **Taramalar:** tarama geçmişi (durum, sayılar, hata), kaynak durumu kartları ve "Yeniden dene".

Kaba görünüm (İlanlar):

```
[Arama: LPG ≤500k ▾]  Sırala: [En yeni ▾]  [x] İlgilenmiyorumları gizle  [ ] Sadece takip
┌──────┬───────────────────────────────┬──────┬─────────┬──────────┬────────┬──────────────┐
│ foto │ Renault Clio 1.2 Joy   YENİ   │ 2014 │ 168.000 │ 455.000₺ │ Ankara │ ☆ Takip  ✕   │
│ foto │ Fiat Linea 1.4 Fire  ↓%4      │ 2013 │ 201.000 │ 420.000₺ │ İzmir  │ ★ Takipte ✕  │
└──────┴───────────────────────────────┴──────┴─────────┴──────────┴────────┴──────────────┘
```

## Test yaklaşımı

- Adaptör ayrıştırıcıları, gerçek sayfalardan kaydedilmiş HTML örnekleri üzerinde test edilir (`backend/tests/fixtures/`, `.gitignore`'da: içerik sitelere ait, repoya girmez). Örnekler kaydedilirken kişisel veri alanları zaten ayrıştırılmadığı için testlerde de görünmez.
- Sağlık kontrolleri için yapay sayfalar: doğrulama ekranı, boş sonuç, alanları eksik sayfa.
- Veritabanı mantığı (fiyat değişimi, eşleşme, 3 saat kuralı, telafi, ilk tarama bildirimi) Docker'daki test PostgreSQL'ine karşı pytest ile.
- Canlı sitelere testlerden istek atılmaz; canlı deneme sadece elle başlatılan tek bir "duman testi" komutuyla, kurallara uygun hızda yapılır.

## Uygulayıcıya bırakılanlar

- arabam.com ve sahibinden.com'un arama adresi yapısı, sayfalama, "en yeni" sıralaması, sonuç sayısının nerede yazdığı ve hangi filtrelerin adres üzerinden desteklendiği: ilk iş olarak siteler elle incelenir ve bulgular adaptör dosyasının başına yazılır. Sitenin sayfaya gömdüğü yapılandırılmış veri (JSON) varsa HTML seçicilere tercih edilir.
- Tablo/sütun adlarının kesin biçimi, API uç noktalarının adları, Next.js bileşen yapısı.
- Docker imajlarının seçimi (Playwright'ın resmî Python imajı makul bir başlangıç).

## Tasarımcının verdiği küçük kararlar (itiraz edilebilir)

- Yeni aramada iki kaynak da varsayılan olarak seçili gelir.
- Bir kaynak engelliyse marka/model listeleri diğer kaynaktan gelir.
- Her fiyat düşüşü bildirilir (eşik yok); mesajda yüzde yazar. Gürültülü olursa eşik eklenir.
- "Yeni" rozeti: ilk görülmesi son 48 saat içinde olan ilan.
- Servisler sadece 127.0.0.1'e açılır; telefondan erişim Faz 2'de Tailscale ile.
- Saat dilimi her yerde Europe/Istanbul.
- Telegram botunun kurulumu (BotFather, sohbet kimliği) README'de adım adım anlatılır.

## Faz 1 bitti sayılır, eğer

- `docker compose up` ile üç servis açılıyor, bilgisayar yeniden başlayınca kendiliğinden geri geliyor.
- Test araması (benzin+LPG, ≤500 bin TL, ≤220 bin km) arayüzden tanımlanıp arabam.com'dan düzenli taranıyor; sahibinden.com ya taranıyor ya da engellendiği açıkça raporlanıyor.
- Fiyat değişimi, yeni ilan ve kaynak hatası Telegram'a düşüyor.
- İki hafta kesintisiz veri birikiyor (Kapı 1).
