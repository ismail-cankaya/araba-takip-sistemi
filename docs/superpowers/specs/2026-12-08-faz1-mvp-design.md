# Faz 1 (MVP) Tasarımı

8 Aralık 2026 · Üst plan: [PLAN.md](../../../PLAN.md) · Sürüm 2 (yarı elle toplama)

## Amaç ve neden

İsmail araba arıyor ve her gün birkaç sitede aynı filtrelerle bakıyor. Sitelerin "bu ilan dün kaç liraydı, kaç gündür yayında, benim aramamda yeni ne var" sorularına cevabı yok. Faz 1'in işi, kendi tanımladığı aramalar için gördüğü ilanları biriktirmek, fiyat geçmişini tutmak ve yeni ilan / fiyat düşüşünü göstermek. Faz 2'deki adil fiyat ve fırsat skoru bu birikmiş geçmişe dayanır; bu yüzden Faz 1'in asıl başarı ölçütü **düzenli ve doğru veri birikmesi**dir (PLAN.md Kapı 1: en az iki haftalık geçmiş).

İlk gerçek (test) araması: **benzin + LPG, 2008 ve sonrası, en çok 500.000 TL, en çok 220.000 km**, marka/model serbest. "Az sorun çıkaran araba" yargısını sistem değil kullanıcı yapar.

## Keşif bulguları (8 Aralık 2026)

- **arabam.com:** Arama sonuç sayfası, ilanları yapılandırılmış bir JavaScript nesnesi olarak taşıyor (`window.model`: `Total`, `TotalPages`, `Page`, `Documents[]`). Test aramasının filtrelerinin tamamı adres parametresi olarak çalışıyor: `/ikinci-el/otomobil?fuel=LPG&maxPrice=500000&maxkm=220000&sort=startedAt.desc&take=50` → 8.186 ilan. Ancak Cloudflare doğrulaması var: düz HTTP isteği ve görünmez (headless) tarayıcı 403 "Just a moment" alıyor; sadece insanın kullandığı normal tarayıcı geçiyor.
- **sahibinden.com:** Normal görünür tarayıcıda bile "Tarayıcınızı kontrol ediyoruz… Devam Et" ekranı çıkıyor.
- Sonuç: otomatik tarama, "bot engeli aşılmaz" kuralını bozmadan bugün iki sitede de veri getiremez.

## Yaklaşımlar ve verilen kararlar

**Toplama yolu.** Konuşulan yollar: (1) otomatik tarama, görünmez tarayıcı: kurala uygun ama bugün iki site de engelliyor, veri gelmez; (2) otomatik tarama, görünür tarayıcıyla ya da kullanıcı doğrulamayı geçtikten sonra botun devam etmesi: doğrulamayı aşmak demek, kurala aykırı, **yapılmayacak**; (3) **yarı elle toplama**: kullanıcı siteleri kendi tarayıcısında gezer, bir tarayıcı eklentisine tıklayınca ekrandaki sonuç sayfası sisteme kaydedilir. **Kullanıcı hata veren siteler için 3'ü seçti**; bugün iki site de hata verdiği için Faz 1'in toplama yolu yalnızca budur. Otomatik tarama, bir site görünmez tarayıcıya izin verirse sonradan eklenecek (aşağıda "Sonraya bırakılanlar").

**Eklenti mi yer imi düğmesi (bookmarklet) mi?** Yer imi düğmesi sitenin güvenlik politikası (CSP) yüzünden bilgisayardaki sisteme veri gönderemeyebilir; Chrome eklentisi bu kısıttan etkilenmez ve sayfanın kendi verisini (`window.model`) okuyabilir. **Karar: Chrome eklentisi** (Edge'de de çalışır), geliştirici modunda "paketlenmemiş" olarak yüklenir.

**Çalıştırma.** Kullanıcı Docker'ı tercih etti: PostgreSQL, Python API ve Next.js arayüzü Docker Compose içinde. Tarayıcı otomasyonu olmadığı için API imajı hafif kalır. Faz 2'deki Ollama Windows'a yerel kurulacak (ekran kartına doğrudan erişim için). Docker Desktop'ın "oturum açılınca başla" ayarı açık olmalı.

**Arama kapsamı.** Kullanıcı **tüm filtreleri kendisi** yapmak istiyor; sistem hazır model listesi veya güvenilirlik yargısı dayatmaz.

## Hedefler

- Kullanıcı birden çok arama tanımlar, tüm filtreleri kendisi seçer.
- Sistem her arama için arabam.com arama linkini filtrelerden kendisi üretir; sahibinden.com linkini kullanıcı sitede filtreleyip yapıştırır.
- Eklenti ile sonuç sayfası tek tıkla kaydedilir; kaç ilan okunduğu, kaçının yeni, kaçının fiyatının değiştiği hemen gösterilir.
- Her ilanın fiyat geçmişi, ilk/son görülme tarihi, kaç gündür görüldüğü.
- Telegram: belirlenen saatlerde "bakma zamanı" hatırlatması (linklerle), her kayıttan sonra yeni ilan + fiyat düşüşü özeti.
- Web arayüzü: arama tanımlama, ilan listesi, ilan detayı ve fiyat grafiği, kayıt geçmişi.
- Docker Compose ile tek komutla ayağa kalkar.

## Hedef olmayanlar (Faz 1'de yok)

- Otomatik (zamanlanmış) tarama, Playwright → bir site izin verirse sonra.
- Kullanıcı doğrulamayı geçtikten sonra programın siteyi gezmesi → hiç yapılmayacak.
- Adil fiyat, fırsat skoru, açıklama analizi, Ollama → Faz 2.
- İki sitedeki aynı aracı birleştirme → Faz 2. Faz 1'de ilan kendi kaynağında tekildir (kaynak + kaynak ilan no).
- İlan detay sayfalarından veri toplama (sadece arama sonuç sayfaları).
- PWA, Tailscale → Faz 2. Kimlik doğrulama yok; servisler sadece 127.0.0.1'e açılır.

## Vazgeçilmez kurallar (anti-hedefler)

- **Bot engeli aşılmaz.** Eklenti sadece kullanıcının kendi açtığı ve ekranda gördüğü sayfayı okur; kendi başına sayfa açmaz, sayfa değiştirmez, düğmeye basmaz, arka planda istek atmaz. Gizlenme, sahte kimlik, CAPTCHA çözücü yoktur.
- **Kayıt kullanıcının tıklamasıyla olur.** Eklenti gezilen her sayfayı kendiliğinden kaydetmez.
- **Kişisel veri saklanmaz.** Satıcı adı, telefon, plaka, galeri adı, üye numarası okunmaz/kaydedilmez. İlan başlığı da saklanmaz (galeriler başlığa kendi adını yazıyor); yerine model adı saklanır. Satıcı tipi (sahibinden / galeri / yetkili bayi) saklanabilir.
- **İçerik yeniden yayınlanmaz.** İlan metni ve fotoğrafı hiçbir yerde yayınlanmaz, başka servise gönderilmez; arayüz kaynağa link verir. Küçük resim kaynağın kendi adresinden gösterilir (URL saklanır, dosya indirilmez).
- **Sessiz hata yok.** Sayfadan ilan okunamazsa bu "0 ilan" olarak değil hata olarak kaydedilir ve eklentide açıkça gösterilir.

## Mimari

```
Chrome (kullanıcının kendi tarayıcısı)
└── eklenti ──POST──▶ http://127.0.0.1:8000/api/yakalamalar

docker compose
├── db   : PostgreSQL 17            (kalıcı volume)
├── api  : Python 3.12, FastAPI     (+ APScheduler: Telegram hatırlatmaları)
└── web  : Next.js (TypeScript)     (http://127.0.0.1:3000, /api/* isteklerini api'ye yönlendirir)
```

Teknolojiler: FastAPI, SQLAlchemy 2 + Alembic, psycopg 3, APScheduler, selectolax (sahibinden HTML ayrıştırma), httpx (Telegram), pytest, uv. Web: Next.js App Router, Recharts. Eklenti: Chrome Manifest V3, düz JavaScript (derleme adımı yok).

Repo düzeni:

```
backend/     Python API (app/, tests/, alembic/)
web/         Next.js arayüzü
extension/   Chrome eklentisi
docs/        tasarım ve plan
docker-compose.yml, .env.example
```

## Arama tanımı

Bir arama şunları taşır; hepsi isteğe bağlı, boş filtre uygulanmaz:

- ad
- marka (çoklu), model (çoklu, markaya bağlı)
- yıl min/maks, km min/maks, fiyat min/maks (TL)
- yakıt (çoklu: benzin, dizel, benzin+LPG, hibrit, elektrik), vites (çoklu: düz, otomatik, yarı otomatik)
- kasa tipi (çoklu), renk (çoklu), il (çoklu)
- satıcı tipi (çoklu: sahibinden, galeri, yetkili bayi)
- sahibinden.com linkleri (kullanıcı yapıştırır, birden çok olabilir)
- arabam.com link(ler)i: filtrelerden otomatik üretilir; kullanıcı isterse üzerine kendi linkini yazar
- hatırlatma saatleri (varsayılan 09:00, 20:00), bildirim açık/kapalı, aktif/pasif

**arabam.com link üretimi.** Doğrulanmış parametreler: `minPrice`, `maxPrice`, `minkm`, `maxkm`, `minYear`, `maxYear`, `fuel` (Benzin, Dizel, Elektrik, Hibrit, LPG = "LPG & benzin"), `gear` (Düz, Otomatik, Yarı Otomatik), `bodytype`, `color`, `membertype` (Sahibinden, Galeriden, Yetkili Bayiden), `sort=startedAt.desc`, `take=50`. Marka/model adres yolunda: `/ikinci-el/otomobil/{marka-model}` (ör. `otomobil/fiat-egea`). Birden çok model seçilirse her model için ayrı link üretilir. Çoklu değerli parametrelerin ve il filtresinin adres biçimi doğrulanmadı: uygulayıcı ilk elle denemede doğrular; olmuyorsa o filtre yerelde uygulanır ve arayüzde belirtilir.

**Marka/model listesi.** arabam.com sayfası tam marka/model ağacını (`window.facets`) taşır. Eklenti bir arabam sayfası kaydederken bu ağacı da gönderir; API saklar (günde en çok bir kez günceller) ve arama formundaki seçim listeleri buradan gelir. Ağaç henüz yoksa marka/model serbest metin olarak yazılabilir.

## Yakalama (kayıt) akışı

1. Kullanıcı arama linkini (arayüzden, Telegram hatırlatmasından ya da kendisi) tarayıcısında açar, istediği sayfaya gider.
2. Eklenti simgesine tıklar. Açılan pencerede: site, sayfa bilgisi ("Sayfa 1 / 164 · 50 ilan · toplam 8.186"), hangi aramaya ait olduğu (sayfa adresi bir aramanın linkiyle eşleşiyorsa o seçili gelir, yoksa listeden seçilir), **Kaydet** düğmesi.
3. Eklenti sayfadan veriyi okur:
   - arabam.com: `window.model` içinden `Total`, `TotalPages`, `Page`, `Documents` (yalnızca izin verilen alanlar) ve varsa `window.facets` marka/model ağacı.
   - sahibinden.com: sonuç tablosunun HTML'i (`#searchResultsTable` veya eşdeğeri) ve sayfa adresi. Ayrıştırma sunucuda yapılır, böylece site değişince düzeltme Python'da ve testli olur.
4. API'ye gönderir. API ayrıştırır, normalleştirir, aramanın filtrelerini yerelde de uygular (site linki farklı filtrelenmiş olabilir), ilanları ekler/günceller, fiyat değiştiyse fiyat geçmişine satır yazar, `yakalamalar` kaydını oluşturur.
5. Eklenti sonucu gösterir: "50 ilan okundu · 7 yeni · 2 fiyat düştü · 3 filtre dışı". Hata varsa ne olduğu (ör. "sayfada ilan tablosu bulunamadı: doğrulama ekranında olabilirsiniz").
6. Bildirim açıksa Telegram'a özet gider.

**Sağlık kontrolü (sunucuda).** Sayfa "sonuç var" diyor ama 0 ilan okunduysa, ya da okunan ilanların %20'sinden fazlasında zorunlu alan (ilan no, fiyat, km, yıl) eksikse yakalama `yapı değişti` hatasıyla kaydedilir, ham gönderi `backend/data/hata_sayfalari/` altına yazılır (seçici onarımı için; 14 gün sonra silinir, repoya girmez). Doğrulama ekranı görünüyorsa eklenti göndermeden uyarır.

**Döviz ve kaporalı ilanlar** atlanır, sayısı yakalamaya yazılır.

## Veri modeli

- `aramalar`: yukarıdaki alanlar; filtreler `jsonb`, linkler `jsonb`, oluşturma/güncelleme zamanı.
- `ilanlar`: kaynak, kaynak_ilan_no (kaynak ile birlikte tekil), url, model adı, marka, model, seri/paket, yıl, km, yakıt, vites, kasa tipi, renk, il, ilçe, satıcı tipi, küçük resim url'si, ilan tarihi (sitede yazıyorsa), ilk_gorulme, son_gorulme, son_fiyat, kullanıcı işaretleri: takip (bool), ilgilenmiyorum (bool), not.
- `fiyat_goruntuleri`: ilan, zaman, fiyat. İlk görülmede ve fiyat her değiştiğinde bir satır.
- `arama_ilan`: arama, ilan, ilk eşleşme zamanı, filtre içi mi (bool).
- `yakalamalar`: arama, kaynak, sayfa adresi, sayfa no, sitenin bildirdiği toplam sonuç ve sayfa sayısı, okunan, yeni, fiyatı değişen, filtre dışı, atlanan (döviz vb.), durum (tamam / hata), hata türü (yapı değişti / doğrulama ekranı / diğer), hata mesajı, zaman.
- `marka_model_agaci`: kaynak, güncellenme zamanı, ağaç (`jsonb`).

Normalleştirme: fiyat ve km tam sayı (`"184.000 TL"` → 184000); yakıt, vites, kasa tipi, satıcı tipi, il sabit değer listelerine çevrilir (`"LPG & benzin"` → `benzin_lpg`, `"Düz"` → `duz`, `"Galeriden"` → `galeri`); marka/model normalleştirilmiş anahtarla (küçük harf, Türkçe karakter sadeleştirme, boşluk → tire) ve ham ad ile saklanır.

## Bildirimler (Telegram)

Bot token ve sohbet kimliği `.env`'de; ayarlanmamışsa sistem çalışır, sadece mesaj gitmez.

- **Hatırlatma:** her aktif aramanın saatlerinde (Europe/Istanbul): "LPG ≤500k: bakma zamanı · son kayıt 11 saat önce" + arama linkleri.
- **Kayıt özeti:** aramaya ilk kez eşleşen ilanlar (en çok 10 satır: marka model, yıl, km, fiyat, il, link; fazlası "ve 14 ilan daha") ve fiyatı düşenler (eski → yeni, yüzde).
- Bir aramanın **ilk kaydı** yeni ilan listesi göndermez; "ilk kayıt: 50 ilan" özeti gider.
- "İlgilenmiyorum" işaretli ilanlar bildirim üretmez.

## Web arayüzü

Türkçe, masaüstü öncelikli, telefonda da okunur.

1. **Aramalar:** liste (ad, filtre özeti, son kayıt zamanı, "Sitede aç" linkleri), oluştur/düzenle formu (tüm filtreler + sahibinden linkleri + üretilen arabam linki önizlemesi), yerelde uygulanan filtre notu.
2. **İlanlar:** arama seçimi, sıralama (en yeni, fiyat, km, yıl, en çok düşen), ek süzme (kaynak, sadece takip, ilgilenmiyorumları gizle varsayılan açık). Satırda: küçük resim, marka model, yıl, km, fiyat, il, kaynak, "yeni" ve "fiyat düştü %x" rozetleri, ilk görülmeden bu yana gün, takip et / ilgilenmiyorum.
3. **İlan detayı:** alanlar, fiyat geçmişi grafiği, ilk/son görülme, kaynağa link, not.
4. **Kayıtlar:** yakalama geçmişi (arama, kaynak, sayfa, sayılar, hata) ve eklentinin kurulum adımları.

Kaba görünüm (İlanlar):

```
[Arama: LPG ≤500k ▾]  Sırala: [En yeni ▾]  [x] İlgilenmiyorumları gizle  [ ] Sadece takip
┌──────┬───────────────────────────────┬──────┬─────────┬──────────┬────────┬──────────────┐
│ foto │ Renault Clio 1.2 Joy   YENİ   │ 2014 │ 168.000 │ 455.000₺ │ Ankara │ ☆ Takip  ✕   │
│ foto │ Fiat Linea 1.4 Fire  ↓%4      │ 2013 │ 201.000 │ 420.000₺ │ İzmir  │ ★ Takipte ✕  │
└──────┴───────────────────────────────┴──────┴─────────┴──────────┴────────┴──────────────┘
```

## Test yaklaşımı

- Ayrıştırıcılar, keşifte görülen yapıya göre elle yazılmış **yapay** örneklerle test edilir (gerçek ilan verisi repoya girmez). Kullanıcının gerçek kayıtlarından çıkan hata sayfaları yerelde kalır.
- sahibinden.com tablo yapısı doğrulanamadı (doğrulama ekranı); ayrıştırıcı bilinen işaretlemeye göre yazılır, ilk gerçek kayıtta sağlık kontrolü yanlışsa açıkça hata verir ve yerel örnekle düzeltilir.
- Veritabanı mantığı (fiyat değişimi, eşleşme, ilk kayıt bildirimi, filtre dışı) Docker'daki test PostgreSQL'ine karşı pytest ile.
- arabam link üretimi birim testli.
- Eklenti: elle kontrol listesi (gerçek bir arabam sayfasında kaydet → arayüzde görün).

## Tasarımcının verdiği küçük kararlar (itiraz edilebilir)

- Her fiyat düşüşü bildirilir (eşik yok); mesajda yüzde yazar.
- "Yeni" rozeti: ilk görülmesi son 48 saat içinde olan ilan.
- Servisler sadece 127.0.0.1'e açılır; telefondan arayüz Faz 2'de Tailscale ile.
- Saat dilimi her yerde Europe/Istanbul.
- Telegram botu ve eklenti kurulumu README'de adım adım.
- arabam linkinde sayfa başına 50 ilan (`take=50`) ve en yeni sıralama.

## Sonraya bırakılanlar

- **Otomatik tarama:** ayrıştırıcılar ve kayıt mantığı kaynaktan bağımsız yazılır; bir site görünmez tarayıcıya izin verirse Playwright ile zamanlanmış tarama aynı `yakalamalar` yoluna eklenir.
- İlan detay sayfası kaydı (açıklama, hasar bilgisi) → Faz 2'nin açıklama analizi için.

## Faz 1 bitti sayılır, eğer

- `docker compose up` ile üç servis açılıyor, bilgisayar yeniden başlayınca kendiliğinden geri geliyor.
- Test araması arayüzden tanımlanıyor, arabam linki doğru üretiliyor, eklentiyle arabam.com sayfaları kaydediliyor; sahibinden.com sayfası ya kaydediliyor ya da neden kaydedilemediği açıkça gösteriliyor.
- Fiyat geçmişi grafikte görünüyor; hatırlatma ve kayıt özeti Telegram'a düşüyor.
- İki hafta düzenli veri birikiyor (Kapı 1).
