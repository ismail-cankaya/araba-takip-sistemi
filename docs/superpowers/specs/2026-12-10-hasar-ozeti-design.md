# Listede hasar özeti ve hasar tercihleri — tasarım

## Amaç
İlan listesinde her ilanın boya / değişen / tramer durumunu kısa bir satırla görmek, üzerine gelince
(telefonda dokununca) parça parça ayrıntıyı açmak. Ayarlardan "kaputu değişen istemiyorum" gibi
kurallar girilebilsin; kurala uymayan ilan ya gizlensin ya da ihlal eden parça kırmızı görünsün.

## Bugünkü durum
- Hasar bilgisi yalnızca açıklama metninden çıkarılıyor (`aciklama.py`, `IlanDetayi.alanlar`):
  `boyali_parcalar`, `lokal_boyali_parcalar`, `degisen_parcalar` serbest metin listeleri, tramer, ağır hasar.
  Açıklama detaylı taramada ya da eklentiyle okunuyor; 155 ilanın 54'ünde var.
- Parça adları dağınık ("kaput", "motor kaputu", "arka kaput", "sağ ön çam", "lastikler"...).
- İki sitenin detay sayfasında yapılandırılmış bir boya/değişen bölümü var, okunmuyor:
  - **arabam.com**: `#tab-damage-information` içinde `window.damage = [...]` JSON'u; 13 parça,
    `Name` ("Motor Kaputu", "Arka Kaput", "Sağ Ön Çamurluk"...) ve `ValueText`
    (`orginal`/`painted`/`changed`/`notset`, lokal boyalı için de bir değer). `.tramer-info` metni
    ("Tramer tutarı belirtilmemiş" ya da tutar).
  - **sahibinden.com**: `.damage-area .car-parts > div` — sınıf adı parça + durum
    (`front-hood original-new`, `front-right-door changed-new`; `painted-new`, `local-painted-new`).
    `.car-damage-info-list` altında "Diğer Parçalar" notları ("Tavan (Dolu Eziği)"). Ağır hasar,
    `.classifiedInfo` içindeki "Ağır Hasar Kayıtlı: Evet/Hayır" satırında.
  - Liste (arama sonuç) sayfalarında bu bilgi yok; yalnızca detay sayfası açılınca gelir.

## Hedefler / hedef olmayanlar
- Hedef: site bölümü okunur; **açıklama esas alınır** (kullanıcı: "sitede gösterilen her zaman gerçek
  olmuyor"). Çelişki varsa açıklama kazanır, çelişki ayrıntıda gösterilir.
- Hedef: parçalar 13 standart ekspertiz parçasına eşlenir; kurallar bu parçalar üzerinden tanımlanır.
- Hedef: liste kartında ve tabloda kısa hasar satırı + ayrıntı; ilan detay sayfasında aynı birleşik görünüm.
- Hedef: Ayarlar'da hasar tercihleri; tek seçimle "gizle" ya da "kırmızı işaretle".
- Hedef olmayan: eski ilanlar için sayfaları yeniden açıp geriye dönük doldurma (yeni detay açılışlarında dolar).
- Hedef olmayan: bildirimleri (push/Telegram) hasar tercihine göre süzmek — sonraki iş.
- Anti-hedef: bilgisi olmayan ilanın "temiz" gibi görünmesi ya da sessizce gizlenmesi.

## Yaklaşımlar
1. **Site bölümünü Python'da HTML'den ayrıştır, açıklamayla birleştir, ilan başına birleşik sonucu sakla
   (seçilen).** Tarama zaten detay HTML'ini alıyor; eklenti de yalnızca hasar bölümünün HTML'ini gönderir,
   tek ayrıştırıcı test edilir. Saklanan birleşik sonuç listede ucuz okunur ve gizleme sayfalamadan önce yapılabilir.
2. Eklentide ve taramada ayrı JS okuyucu: iki ayrıştırıcı, iki kat bakım.
3. Yalnızca açıklama: bugünkü veriyle olur ama bilgi oranı düşük kalır ve kullanıcı site bölümünü istedi.

## Tasarım

### Standart parçalar ve durumlar (`app/hasar.py`)
- Parça anahtarları (sıra sabit): `on_tampon, kaput, tavan, bagaj, arka_tampon, sol_on_camurluk,
  sol_on_kapi, sol_arka_kapi, sol_arka_camurluk, sag_on_camurluk, sag_on_kapi, sag_arka_kapi,
  sag_arka_camurluk`; görünen adlar ("Kaput", "Sol ön çamurluk"...).
- Durumlar: `orijinal | lokal | boyali | degisen`; bilinmeyen parça sözlükte yer almaz.
- `parca_anahtari(ad) -> str | None`: serbest metni eşler. Kurallar: "motor kaputu", "kaput", "ön kaput" → kaput;
  "arka kaput", "bagaj", "bagaj kapağı" → bagaj; "çam"/"çamurluk" + sağ/sol + ön/arka → çamurluk;
  kapı + sağ/sol + ön/arka → kapı; "ön/arka tampon"; "tavan". Yön eksikse (ör. "sağ çamurluk", "ön kapılar")
  eşlenmez → `diger`.
- Site ayrıştırıcıları: `arabam_hasar(html)`, `sahibinden_hasar(html)` → `{"parcalar": {anahtar: durum},
  "diger": [str], "tramer": int|None, "agir_hasar": bool|None}`; bölüm yoksa `None`. arabam'da `notset`,
  sahibinden'de bilinmeyen sınıf → parça eklenmez. Bölüm var ama yapı tanınmıyorsa `None` + log.
- `birlestir(site, aciklama_alanlari) -> dict | None` (ikisi de yoksa `None`):
  1. Site parçalarıyla başla.
  2. Açıklamanın bir kategori listesi `null` değilse (açıklama o kategori hakkında konuşuyorsa) o kategori
     için açıklama esastır: sitede o kategoride olup açıklamada geçmeyen parça o kategoriden çıkarılır
     (durumu bilinmiyor olur) ve `cakismalar`a yazılır ("Sitede değişen: kaput; açıklamada geçmiyor").
     Üç liste de boş (hatasız) ise site parçaları `orijinal` olur.
  3. Açıklamada geçen her eşlenmiş parça açıklamadaki durumu alır (sitedekini ezer; fark `cakismalar`a).
     Eşlenemeyenler `diger`e `"<ad> (<durum>)"` olarak eklenir.
  4. Tramer ve ağır hasar: açıklamada varsa o, yoksa site.
  - Çıktı: `{"parcalar", "diger", "tramer", "agir_hasar", "cakismalar", "kaynaklar": ["site","aciklama"]}`.

### Saklama
- `Ilan.site_hasar` (JSONB, null): ayrıştırılmış site bölümü + `zaman`.
- `Ilan.hasar` (JSONB, null): `birlestir` sonucu; site bölümü ya da açıklama analizi her değiştiğinde
  `hasar.guncelle(session, ilan)` ile yeniden hesaplanır. Göç 0010 iki sütunu ekler ve mevcut açıklama
  analizlerinden `hasar`ı doldurur (54 ilan hemen dolar).
- `HasarTercihi` tablosu (tek satır, JSONB `degerler`, `MaliyetAyari` gibi).

### Veriyi alma
- Tarama (`isci._detaylar`): detay HTML'inden `hasar_bul(site, html)` çağrılır, açıklama okunamasa da
  saklanır.
- Eklenti: `aciklamaOku` hasar bölümünün `outerHTML`'ini de döndürür (arabam `#tab-damage-information`,
  sahibinden `.damage-area` + "Ağır Hasar Kayıtlı" satırı; satıcı/iletişim bilgisi içermez). `/api/aciklamalar`
  isteği isteğe bağlı `hasar_html` alanını kabul eder (≤ 200 KB). Açıklama bulunmasa da hasar bölümü
  gönderilebilir (`metin` isteğe bağlı olur, en az biri gerekir).

### Tercihler
- Biçim: `{"parcalar": {anahtar: "farketmez"|"degisen"|"boya"}, "en_cok_degisen": int|None,
  "en_cok_boyali": int|None, "tramer_ust": int|None, "agir_hasar": bool, "eylem": "isaretle"|"gizle"}`.
  - `degisen`: bu parça değişen olmasın. `boya`: değişen de boyalı da olmasın (lokal boya serbest).
  - `en_cok_boyali` boyalı sayar; lokal boyalı sayılmaz.
- `ihlaller(hasar, tercih) -> list[str]`: ihlal eden parça anahtarları ve `"degisen_sayisi"`,
  `"boyali_sayisi"`, `"tramer"`, `"agir_hasar"`. Bilinmeyen değer hiçbir kuralı ihlal etmez.
- `eylem == "gizle"`: `GET /api/ilanlar` ve ana sayfa listeleri ihlali olan ilanları sayfalamadan önce çıkarır
  (ihlal kümesi `hasar` dolu ilanlardan Python'da hesaplanır, `Ilan.id.notin_`). Yanıt `hasar_gizlenen`
  sayısını taşır; liste "3 ilan hasar tercihiniz nedeniyle gizlendi · Göster" der (`hasar_gizle=false`
  sorgu parametresi o anlık gösterir). Takipteki ilanlar hiçbir zaman gizlenmez.
- `eylem == "isaretle"`: ilanlar görünür, ihlal kırmızı.
- API: `GET /api/hasar-tercihi`, `PUT /api/hasar-tercihi` (tam nesne, doğrulanır).

### API çıktısı
- `IlanOzet.hasar: HasarOzeti | None` (birleşik nesne) ve `IlanOzet.hasar_ihlal: list[str]`.
- `IlanListesi.hasar_gizlenen: int`.

### Arayüz
- `shared/ui/HasarSatiri`: kart ve tabloda tek satır.
  - Bilgi yok: gri "Hasar bilgisi yok".
  - Temiz (hiç boyalı/değişen yok, tramer yok/0): yeşil "Boyasız, değişensiz".
  - Aksi: "2 değişen · 3 boyalı · 1 lokal · 8 bin TL tramer"; ihlal varsa ilgili kısım kırmızı ve başta
    ihlal eden parça adı ("Kaput değişen").
  - Ağır hasar varsa kırmızı "Ağır hasar".
- Ayrıntı: bilgisayarda üzerine gelince / odaklanınca açılan küçük kutu; telefonda satıra dokununca açılır
  (kartın bağlantısının üstünde, `z-10`). İçerik: kategori başına parça adları, diğer notlar, tramer,
  ağır hasar, kaynak ("site + açıklama"), çelişkiler.
- Tablo: "Hasar" sütunu, aynı satır ve ayrıntı.
- İlan detay: "Açıklamadaki bilgiler" bölümünün üstünde "Boya / değişen" bölümü; 13 parça listesi
  durum rozetleriyle, çelişkiler ve kaynak.
- Ayarlar: "Hasar tercihleri" kartı. 13 parça için üç seçenekli seçim (Fark etmez / Değişen olmasın /
  Boya da olmasın), en çok değişen / boyalı sayısı, tramer üst sınırı, "Ağır hasarlı olmasın", eylem seçimi
  (Kırmızı işaretle / Listeden gizle). Kaydet düğmesi.

## Benim kararlarım (kullanıcı düzeltebilir)
- Bilgisi olmayan ilanlar gizlenmez; gri "Hasar bilgisi yok" ile görünür.
- Eylem tek ve geneldir (kural başına ayrı "gizle/işaretle" yok).
- Takipteki ilanlar gizlenmez.
- Lokal boya "boya da olmasın" kuralını ihlal etmez.

## Kurucuya kalanlar
- Ayrıntı kutusunun bileşen yapısı, renk tonları (mevcut `turuncu`/`dusus` belirteçleri + kırmızı).
- arabam'da lokal boyalı `ValueText` değeri gerçek örnekte görülmedi: `local` içeren her değer lokal sayılır.

## Test
- `test_hasar.py`: parça eşleme, iki site ayrıştırıcısı (gerçek sayfalardan kırpılmış örnek HTML),
  birleştirme kuralları (açıklama kazanır, çelişki kaydı, hatasız), ihlaller.
- API: liste çıktısında `hasar`/`hasar_ihlal`, gizleme ve `hasar_gizlenen`, takiptekinin gizlenmemesi,
  tercih GET/PUT doğrulaması, açıklama ucunda `hasar_html`.
- Tarama: detay işinde hasar bölümünün saklanması.
- Web: `HasarSatiri` durumları, ayar formu.
