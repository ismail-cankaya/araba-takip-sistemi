# Otomatik tarama (hızlı / detaylı mod) — tasarım

9 Aralık 2026 · Üst plan: [PLAN.md](../../../PLAN.md) · Önceki toplama tasarımı: [Faz 1](2026-12-08-faz1-mvp-design.md)

## Amaç ve neden

İsmail her gün siteye gidip linki açmak, eklentiye tıklamak istemiyor. Sistem arabam.com ve sahibinden.com'u **onun belirlediği programa göre kendisi**, ekranda görünmeden tarasın. İlan tablosundaki bilgiler çoğu zaman eksik, asıl bilgi (hasar, tramer, boya, değişen, takas) **açıklamada** yazıyor; bu yüzden ilanlara tek tek girip açıklamaları da okuyup analiz etmeli. İki mod olsun: **Hızlı** (yalnız sonuç listeleri) ve **Detaylı** (ilanların açıklamaları da). Hangi aramanın ne zaman, hangi modda, ne kadar taranacağını kendisi ayrıntılı programlayabilsin.

Sıra: bu tasarım → web arayüzünü modern ve profesyonel hâle getirme (ayrı tasarım) → Telegram (en son).

Başarı: kullanıcı haftalarca hiçbir siteye elle girmeden, her programlı taramada yeni ilanların ve fiyat değişimlerinin kaydedildiğini, detaylı taramalarda açıklama analizlerinin geldiğini görür; bir şey ters giderse (doğrulama, giriş duvarı, sayfa yapısı değişti) sessizce değil bildirimle öğrenir.

## Deneme bulguları (9 Aralık 2026)

API imajı (Debian 13) içinde, Debian'ın `chromium` paketi + Playwright (Python), tek sayfa açılışlarıyla:

| Deneme | arabam.com | sahibinden.com |
|---|---|---|
| Görünmez (headless) Chromium | 403 "Bir dakika lütfen..." | 403 |
| Normal (headful) Chromium, Xvfb sanal ekranında, gizleme yok | Liste 200, `window.model` 50 ilan; ilan detayı 200, açıklama `#tab-description` içinde | 403 → `secure.sahibinden.com/giris` ("giriş yapmanız gerekmektedir") |

- arabam ilan detay linkleri listede `a[href*="/ilan/"]` olarak ve `window.model.Documents[i].Url` alanında var.
- Kullanıcının kendi tarayıcısında sahibinden girişsiz gezilebiliyor; konteynerdeki tarayıcıdan ise giriş isteniyor. Kullanıcı bunun için **yeni bir sahibinden hesabı** açacak (ana hesabının kapanma riskine girmemek için).
- Docker Hub ve mcr.microsoft.com'dan imaj çekme bu bilgisayarda o gün "EOF" ile koptu; apt ve pip ise çalıştı. Bu yüzden tarayıcı imajı yerelde zaten olan `python:3.12-slim` katmanı üzerine apt ile kurulur, yeni temel imaj çekilmez.

## Kurallar

Faz 1'deki "eklenti yalnızca kullanıcı tıklayınca, yalnızca açık sayfayı okur" kuralı bu özellik için **kullanıcının kararıyla kalkıyor**: sistem kendi başına sayfa açar, sayfa değiştirir, ilanlara girer. Kalan ve değişmeyen kurallar:

- **Engel aşılmaz, gizlenilmez.** Tarayıcı olduğu gibi çalışır: sahte parmak izi, "stealth" eklentisi, `navigator.webdriver` gizleme, CAPTCHA çözücü, proxy/IP değiştirme yok. Tarayıcı Xvfb sanal ekranında normal Chromium olarak açılır; bu gizleme değil, ekranın bilgisayarda değil bellekte olmasıdır.
- **Doğrulama veya giriş duvarı çıkarsa tarama o sitede durur** ve kullanıcıya bildirim gider. Kullanıcı canlı görünümden (aşağıda) giriş yapar ya da doğrulamayı kendisi geçer; sistem bundan sonra devam eder. Sistem doğrulama düğmesine kendisi basmaz.
- **İnsan hızı ve günlük sınır** (Ayarlar'da değiştirilebilir, varsayılanlar aşağıda). Tek tarayıcı, tek sekme, aynı anda tek iş.
- **Kişisel veri saklanmaz** (Faz 1 kuralı aynen): satıcı adı, telefon, plaka, galeri adı, ilan başlığı saklanmaz; açıklama metni analiz edilir, kendisi saklanmaz (mevcut `aciklama.analiz_et` davranışı).
- **Sessiz hata yok.** 0 ilan okunan, giriş sayfasına düşen, beklenen alanı bulamayan tarama "başarılı" sayılmaz; hata olarak kaydedilir, ham sayfa mevcut `backend/data/hata_sayfalari/` mekanizmasıyla saklanır.

## Hedefler, hedef olmayanlar, istenmeyenler

**Hedefler**
- Programlı ve elle ("Şimdi tara") tarama, iki sitede, iki modda.
- Detaylı modda seçilen ilanların açıklamalarının okunması ve Ollama ile analizi (mevcut analiz hattı).
- Ayrıntılı programlama: arama başına program satırları (gün + saat + mod + siteler) ve sınırlar.
- sahibinden'e web arayüzünden canlı görünümle giriş.
- Tarama geçmişi ve canlı ilerleme; sorunlarda push bildirimi (Telegram geldiğinde oraya da).

**Hedef olmayanlar**
- Yeni siteler, fotoğraf indirme, birden çok paralel tarayıcı.
- Ekranı yapay zekâyla kullanan (computer use) tarama: sayfalar yapılandırılmış; klasik kod daha hızlı, ucuz ve test edilebilir. Yapay zekâ yalnızca açıklama analizinde.
- Eklentinin kaldırılması: elle yol olarak kalır.

**İstenmeyenler (çalışsa bile başarısızlık sayılır)**
- Hesabın kapanması ya da ev IP'sinin engellenmesi (bu yüzden sınırlar ve "engel aşılmaz").
- Doğrulama sayfasını ilan listesi sanıp boş/yanlış veri kaydetmek.
- Bilgisayarı yavaşlatması: tarayıcı yalnızca iş varken açık, işten sonra kapanır.

## Yollar

| Yol | Artı | Eksi |
|---|---|---|
| A) Docker içinde tarayıcı | Tamamen görünmez, Chrome kapalıyken de çalışır, tek `docker compose up` | Site engellerse o sitede çalışmaz |
| B) Windows'ta ayrı robot Chrome profili + eklenti | Gerçek Chrome, geçme ihtimali en yüksek | Görev çubuğunda pencere, oturum açık olmalı, ayrı mekanizma |
| C) Karma: önce A, engelleyen site için B | İkisinin iyisi | B'nin bakımı |

**Kullanıcı C'yi seçti.** Deneme sonrası durum: arabam.com A ile çalışıyor. sahibinden A'da giriş istiyor; önce A + girişle denenir. Girişten sonra da engel sürerse B yolu **ayrı bir tasarımla** eklenir; bu planda B kurulmaz.

"Her işlem için ayrı tarayıcı profili" konuşuldu: her taramada sıfır profil, doğrulama çerezini ve oturumu kaybeder, daha sık sorgulanır. **Karar (Claude'un önerisi, kullanıcı itiraz etmedi):** site başına **bir kalıcı profil** (`arabam`, `sahibinden`), kullanıcının kişisel tarayıcısından tamamen ayrı.

## Mimari

```
web (Next.js) ──▶ api (FastAPI + APScheduler) ──▶ PostgreSQL
                     │  iş ekler: tarama_isleri          ▲
                     ▼                                   │ sonuçları yazar
               tarayici (yeni konteyner) ────────────────┘
               Xvfb + Chromium + Playwright, işi sıradan alır
               x11vnc + noVNC (127.0.0.1:6080) → canlı görünüm
               kalıcı profiller: volume tarayici_profil
                     │
                     └──▶ Ollama (Windows, host.docker.internal) açıklama analizi
```

- **Yeni servis `tarayici`.** API ile aynı Python kodunu kullanır (aynı `backend/` kaynağı, ayrı Dockerfile ya da aynı Dockerfile'da ayrı hedef), üzerine `chromium xvfb xauth x11vnc novnc websockify` (apt) ve `playwright` (Python; Chromium indirilmez, `executable_path=/usr/bin/chromium`). API imajı hafif kalır; tarayıcı çökerse API etkilenmez.
- **İş sırası veritabanında.** Ayrı kuyruk sistemi yok: `tarama_isleri` tablosu, işçi `SELECT ... FOR UPDATE SKIP LOCKED` ile sıradaki işi alır, birkaç saniyede bir yoklar. Aynı anda tek iş.
- **Tarayıcı ömrü.** İş yokken Chromium kapalı; iş gelince site profiliyle açılır, iş bitince kapanır. Xvfb ve noVNC sürekli açık (hafif).
- **Kayıt hattı aynı.** İşçi sayfadan okuduğunu eklentinin gönderdiği biçimle mevcut `kayit.yakalama_isle` fonksiyonuna verir (arabam: `window.model` + `window.facets`; sahibinden: sonuç tablosu HTML'i). Böylece yeni/fiyat değişti hesapları, sağlık kontrolü, aynı araç birleştirme, değerleme, bildirimler bugünkü gibi çalışır. Yakalamaya "kaynak: otomatik" işareti eklenir.
- **Açıklama hattı aynı.** Detay sayfasından okunan açıklama mevcut `aciklama.analiz_et` ile işlenir.

## Hızlı ve detaylı mod

**Hızlı:** aramanın o sitedeki linkleri (arabam: `link_uret` ile üretilen; sahibinden: kullanıcının yapıştırdığı linkler) açılır, en çok `azami_sayfa` sayfa gezilir (sonraki sayfaya adres parametresiyle gidilir, düğmeye basılmaz), her sayfa `yakalama_isle`'ye verilir. Sonuç sayfası "son sayfa" ya da sayfadaki tüm ilanlar zaten bilinen ve fiyatı değişmemişse (`erken_dur` açık ise) durulur.

**Detaylı:** önce hızlı mod çalışır, sonra o taramada görülen ilanlardan detayına girilecekler seçilir ve tek tek açılır:
- Seçim kuralı (arama başına ayar, çoklu seçim): **yeni ilanlar**, **fiyatı değişenler**, **hiç analiz edilmemişler**, ya da **hepsi**. Varsayılan: ilk üçü.
- Sıralama: önce fırsat skoru yüksek olanlar (değerleme varsa), sonra yeniler.
- En çok `azami_detay` ilan (varsayılan 50). Kalanlar bir sonraki detaylı taramaya kalır.
- Detay sayfasında açıklama okunur (arabam `#tab-description`; sahibinden seçicisi uygulamada doğrulanır ve test sabitiyle kilitlenir), `analiz_et`'e verilir. Açıklama bulunamazsa ilan "açıklama okunamadı" olarak işaretlenir, tarama devam eder; bir taramada %30'dan fazlası okunamazsa iş `yapı değişti` uyarısı alır.

## Program ve ayarlar

**Arama başına (Aramalar → arama → "Otomatik tarama" bölümü)**
- Otomatik tarama açık/kapalı.
- Program satırları, her biri: günler (Pzt–Paz çoklu), saat, mod (hızlı/detaylı), siteler (arabam / sahibinden). Örnek: "Her gün 09:00 hızlı, her iki site" + "Pzt-Cum 20:00 detaylı, yalnız arabam" + "Cmt 11:00 detaylı, her iki site".
- `azami_sayfa` (varsayılan 3 = 150 ilan), `azami_detay` (50), detay seçim kuralı, `erken_dur` (açık).
- Otomatik tarama açık olan aramada eski "bakma zamanı" hatırlatması gönderilmez (yerine tarama özeti gider). Kapalı aramada hatırlatma bugünkü gibi çalışır.

**Genel (yeni Ayarlar sayfası → "Tarama")**
- Site aç/kapat (ör. sahibinden'i geçici kapat).
- Bekleme aralıkları (rastgele, min–maks): sayfalar arası 20–40 sn, ilan detayları arası 15–30 sn.
- Aynı arama + site için iki tarama arası en az süre: 3 saat (elle taramada uyarı verir, kullanıcı yine de başlatabilir).
- Site başına günlük üst sınır: 40 sayfa, 200 ilan detayı. Dolunca o günün kalan işleri "sınır doldu" ile atlanır.
- Sessiz saatler: 00:00–07:00 arası programlı tarama başlamaz.
- Doğrulama/giriş beklerken bekleme süresi: 30 dk; dolarsa o sitenin işi atlanır, diğer site devam eder.

**Kaçan taramalar.** Bilgisayar programlı saatte kapalı ya da uykudaysa, açılınca son 12 saat içinde kaçan her arama+site için **bir** tarama sıraya girer (APScheduler `misfire_grace_time` + başlangıçta kontrol).

**Elle tarama.** Arama satırında ve detayında "Şimdi tara: Hızlı / Detaylı" düğmeleri.

## sahibinden girişi ve canlı görünüm

Kullanıcının kendi tarayıcısındaki gözlemi: sahibinden önce "Tarayıcınız kontrol ediliyor" ekranı gösteriyor, kendiliğinden açılıyor, ardından giriş istiyor.

**Otomatik giriş (kullanıcı isteği, birincil yol).** Kullanıcı `.env`'e `SAHIBINDEN_EPOSTA` ve `SAHIBINDEN_SIFRE` yazar (`.env` git'e girmez). İşçi bir sahibinden sayfasında giriş sayfasına (`secure.sahibinden.com/giris`) düşerse:
- Önce "kontrol ediliyor" ekranı varsa en çok 30 sn **kendiliğinden geçmesini bekler**; düğmeye basmaz.
- Giriş formunu `.env`'deki bilgilerle doldurur, "Oturum açık kalsın"ı işaretler, gönderir.
- Sonuç giriş sayfası değilse devam eder. Hâlâ giriş sayfasıysa, doğrulama kodu (SMS/e-posta), CAPTCHA ya da "şifre hatalı" görünüyorsa **tekrar denemez**: iş `kullanici_bekleniyor` olur, bildirim gider, kullanıcı canlı görünümden tamamlar.
- Hesap kilitlenmesin diye otomatik giriş denemesi 6 saatte en çok 1 kez; başarısız deneme sonrası kullanıcı canlı görünümden giriş yapana kadar otomatik giriş durur.
- Bilgiler yalnızca `tarayici` konteynerine verilir (API ve web görmez), log'a, veritabanına, hata sayfası kayıtlarına yazılmaz (giriş sayfası HTML'i hata kaydı olarak saklanmaz).
- Bilgiler boşsa yalnızca aşağıdaki elle giriş yolu çalışır.

**Elle giriş (yedek yol).**
- Ayarlar → Tarama'da **"sahibinden'e giriş yap"** düğmesi. Basınca API işçiye "oturum aç" işi verir; işçi sahibinden profiliyle Chromium'u açıp giriş sayfasına gider.
- Web arayüzü açılan sayfada konteynerin ekranını **canlı görünüm** olarak gösterir (noVNC, `127.0.0.1:6080`, yalnızca yerel; web sayfasında gömülü ya da yeni sekmede). Kullanıcı yeni hesabıyla giriş yapar, "Oturum açık kalsın"ı işaretler, **Bitti**'ye basar. İşçi sayfanın artık giriş sayfası olmadığını doğrular, tarayıcıyı kapatır; oturum profil klasöründe kalır.
- Taramada giriş/doğrulama sayfasına düşülürse (adres `secure.sahibinden.com/giris`, arabam "Bir dakika lütfen" başlığı, ya da beklenen tablo/`window.model` yok): iş `kullanici_bekleniyor` olur, push bildirimi "sahibinden giriş istiyor — canlı görünümü aç" gider, tarayıcı açık bekler. Kullanıcı canlı görünümden çözer ve **Devam**'a basar ya da bekleme süresi dolar.
- Canlı görünüm her zaman açılabilir (bir taramayı izlemek için de).
- Şifre yalnızca `.env`'de durur (otomatik giriş için); veritabanına ve profile yazılmaz. Oturum, tarayıcının kendi profilindeki çerezlerle volume'de durur.

## Veri

- `tarama_isleri`: id, arama_id, site, mod, tetikleyen (program / elle / kaçan), durum (`bekliyor`, `calisiyor`, `kullanici_bekleniyor`, `bitti`, `hata`, `atlandi`), sebep (hata/atlama açıklaması), planlanan, başlangıç, bitiş, sayfa_sayisi, ilan_okunan, yeni, fiyat_degisen, detay_acilan, analiz_edilen, aciklama_okunamayan, yakalama_idleri.
- `aramalar`'a: `otomatik` (bool), `program` (JSONB: program satırları), `tarama_ayarlari` (JSONB: azami_sayfa, azami_detay, detay_secimi, erken_dur). Mevcut `saatler` alanı hatırlatma için kalır.
- Genel tarama ayarları: mevcut `sistem_anahtarlari` tablosunda tek JSON kayıt.
- Site oturum durumu (son giriş zamanı, son "giriş istendi" zamanı) da `sistem_anahtarlari`'nda.

## Arayüz (bu tasarımdaki asgari kısım)

Bu tasarım işlevsel ekranları ekler; görsel yenileme sonraki tasarımda tüm siteyle birlikte yapılır.
- **Taramalar** sayfası: sıradaki, çalışan (canlı ilerleme: "sayfa 2/3 · 14/50 ilan detayı"), geçmiş işler; iptal; "canlı görünüm" bağlantısı.
- **Aramalar**: "Otomatik tarama" bölümü (program satırları düzenleyici), "Şimdi tara" düğmeleri, son otomatik tarama özeti.
- **Ayarlar → Tarama**: genel ayarlar, site oturum durumu, giriş düğmesi.
- Bildirimler (push, Telegram gelince o da): tarama özeti (mevcut kayıt özeti biçimi + "12 açıklama analiz edildi"), kullanıcı bekleniyor, yapı değişti, günlük sınır doldu.

## Test

- Saf mantık birim testli: program satırlarından sıradaki çalışma zamanları, sessiz saat, en az aralık, günlük sınır, kaçan tarama hesabı; detay seçim kuralı ve sıralaması; iş durum geçişleri; giriş/doğrulama sayfası tanıma (kaydedilmiş HTML sabitleriyle).
- Detay sayfası açıklama okuyucu: arabam ve sahibinden detay sayfalarından kaydedilmiş HTML sabitleriyle (kişisel bilgiler sabitten silinerek).
- İşçi, tarayıcı arayüzü (Playwright sayfası) bir ince katmanın arkasında; testlerde sahte sayfa nesnesiyle iş akışı (hızlı → detaylı, doğrulama → bekle → devam/atla) denenir.
- Gerçek sitelere karşı otomatik test yok; uygulama sonunda tek bir elle doğrulama: arabam hızlı + detaylı tam tarama, sahibinden giriş + hızlı tarama.

## Uygulayıcıya kalanlar

- `tarayici` imajını aynı Dockerfile'da ayrı hedef olarak mı, ayrı Dockerfile olarak mı kuracağı.
- noVNC'yi web sayfasına gömme ya da yeni sekmede açma.
- sahibinden detay sayfası açıklama seçicisi ve sonuç sayfası sayfalama parametresi (`pagingOffset` olduğu biliniyor, doğrulanmalı).
- Push bildirim metinlerinin ayrıntısı.

## Claude'un verdiği kararlar (kullanıcı kontrol etsin)

1. Site başına tek kalıcı profil (her işleme ayrı profil değil).
2. Varsayılan sınırlar: sayfa arası 20–40 sn, detay arası 15–30 sn, arama başına 3 sayfa ve 50 detay, site başına günde 40 sayfa ve 200 detay, aynı arama+site için en az 3 saat aralık, sessiz saat 00:00–07:00.
3. Detaylı modda varsayılan olarak yalnız yeni, fiyatı değişen ve hiç analiz edilmemiş ilanlara girilir.
4. Otomatik taraması açık aramada "bakma zamanı" hatırlatması kapanır.
5. Doğrulama/giriş beklemesi 30 dk, sonra o site atlanır.
6. Windows robot profili yolu (B) yalnızca sahibinden girişten sonra da engellerse, ayrı tasarımla.
7. sahibinden arama linki bugünkü gibi arama başına **bir kez** yapıştırılır (filtrelerden üretilmez; sahibinden'in adres parametreleri doğrulanmadı). Sonrasında her şey otomatik.
