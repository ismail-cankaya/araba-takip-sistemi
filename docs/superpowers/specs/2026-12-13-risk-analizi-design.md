# Otomatik Risk Analizi — Tasarım

## Amaç
Bir ilanın detayı tarandığında açıklama, fotoğraflar ve varsa ekspertiz raporu / tramer görseli otomatik analiz
edilsin; taksi/ticari/kiralık geçmişi, tramer tutarı, boyalı/değişen parçalar, ağır hasar, airbag, motor/şanzıman
işlemi gibi bulgular tek bir risk profilinde toplansın. Çıkış noktası: site "orijinal" diyen bir ilanın fotoğraftaki
ekspertiz raporunda boyalı ve değişen parçalar vardı.

## Kararlar (İsmail, 2026-12-13)
- Yol haritası aşağıdaki haliyle onaylandı. Her aşama ayrı dalda yapılır, testleri çalıştırılır, commit'lenir ve
  push edilir; **main'e onay olmadan merge edilmez**.
- Açıklamadan kısa alıntılar saklanabilir: en çok 120 karakter, telefon ve ad temizlenmiş.
- Yerel görsel model: `qwen3-vl:8b-instruct`. Düşünen `qwen3-vl:8b` bu donanımda cevap üretemediği için silindi.

## İnceleme bulguları (2026-12-13)
- Donanım: RTX 3070 Ti Laptop 8 GB, 32 GB RAM. `qwen3-vl:8b-instruct` 6,6 GB (%16 işlemcide).
- Fotoğraf sınıflandırma (512 px): ~1,7 sn/foto; 6 ilan, 133 fotoğrafta 3 belgenin üçü doğru sınıfta, yanlış alarm yok.
- Tramer ekranı: iki kayıt, tarih ve tutar doğru (~5 sn).
- Ekspertiz şeması: serbest listede parça uydurdu; 13 sabit parçalı kapalı şemada 1536 px'te 12/13 doğru
  (tavanı kaçırdı), 1280 px'te 2/13. Çözünürlüğe çok duyarlı; doğruluk Aşama 5'te ölçülecek.
- Açıklamayı tek seferde geniş bir şemayla çıkarmak (qwen2.5:7b ve qwen3-vl) güvenilmez: tramer durumu hep "yok",
  uydurma "kiralık", bayi reklamı "ticari". Sayılar ve anahtar kelimeler kurallarla; model yalnızca dar sorularda ve
  verdiği her alıntı metinde birebir doğrulanarak kullanılır.
- Satıcının "ekspertiz fotoğraflarda" demesi güvenilmez: iki ilanda rapor fotoğrafı yoktu.

## Aşamalar
0. **Acil birleştirme düzeltmesi.** Modelin boş listesi "parça yok" sayılmaz; tramer/hasar kaydı/ağır hasarda kural
   esas; yeni tramer kalıpları; "hatasız/boyasız" yalnızca araç geneli için ve metin aynı konuda hasar anlatmıyorsa
   geçerli; bakım kalemleri ve metinde geçmeyen parçalar atılır; analiz sürümü. Kaynaklar birbirinin hasarını
   silmez: kötü olan alınır, fark çakışma olarak yazılır. Eski kayıtlar 0014 geçişiyle yeniden hesaplanır.
1. **Açıklama bulguları ve alıntılar.** `{tür, değer, alıntı, kaynak, güven}`; kurallar alıntı aralığını bulur,
   model yalnızca belirsiz cümlelere kapalı sorular sorar; metinde birebir bulunmayan alıntı atılır.
2. **Fotoğraf analizi.** Detay sayfasından foto adresleri; geçici indirme, 512 px sınıflandırma, belgelerde
   1536 px okuma (ekspertiz: 13 sabit parça; tramer: kayıt satırları). Fotoğraflar analizden sonra silinir
   (tramer ekranında şasi no var), sonuç foto adresine göre saklanır.
3. **Birleşik risk profili.** Konu başına kaynaklar (site, açıklama, ekspertiz görseli, tramer görseli);
   belge > site > açıklama; çelişkide en kötü durum ve gerekçe; kaynak yoksa ya da güven düşükse "belirsiz".
4. **Sıralama ve arayüz.** Hasar sınıfı profilden; taksi/ticari/kiralık ayrı sınıf; belirsiz → "bilinmiyor";
   ilan kartında rozetler ve kaynak/alıntı gösterimi.
5. **Doğruluk ölçümü.** 40 ilanlık doğrulama seti (en az 15'inde rapor/tramer görseli); ön-etiket + İsmail'in
   onayı; parça doğruluğu, değişen/tramer duyarlılığı, taksi ve çelişki tespiti; eşikler İsmail'le belirlenir.
6. **Otomatik çalışma ve geriye dönük.** Tarama HTML ve foto listesini kaydeder, analiz kuyruğa düşer; ayrı işçi
   (~1 dk/ilan); eski ilanlar düşük öncelikle; sürümü eski analizler yenilenir.

## Aşama 1 sonucu (feature/risk-asama-1-aciklama)

- **Ham metin ve özet ayrı saklanır:** `aciklama_surumleri` tablosu (geçiş 0015). Ham metin hiç değiştirilmeden
  saklanır, açıklama değişince yeni satır açılır ve eski satırlar kalır. Ham metin Ollama çalışmasa da kaydedilir.
  Yapay zekâ özeti yerel modelle üretilir; model telefonu ve e-postası temizlenmiş metni görür. Özet üretilemezse
  sonraki taramada yeniden denenir. Ham metin buluta gönderilmez.
- **Alıntılı bulgular:** `ilan_detaylari.bulgular` alanında `{tur, deger, alinti ≤120, yontem, guven, ton}` biçiminde.
  - Bulgu türleri: tramer, hasar kaydı, ağır hasar, parça, parça sayısı, genel beyan, kullanım (taksi/ticari/kiralık/
    hususi), airbag, motor, şanzıman, km ve ekspertiz.
  - Bulguları kurallar bulur. Model iki dar işte kullanılır:
    - Kuralın karar veremediği kullanım cümlesi için kapalı bir soru. Cevap ancak cümlede ilgili sözcük geçiyorsa alınır.
    - Açıklama modelinin bulduğu parçalar. Parça ile durum sözcüğü aynı virgül bölümünde geçmeli ve kurallar o parçaya
      başka bir durum vermemiş olmalı.
  - Alıntılarda kişi adları "[ad]" ile örtülür.
- `aciklama.SURUM = 3`. Kurallar artık "X değişen" ve "değişen parçalar: X, Y" kalıplarındaki parçaları da bulur.
- Tarama, açıklamayı satır sonlarını koruyarak okur.
- Arayüz: yapay zekâ özeti, alıntılı bulgular ve "Orijinal açıklamayı göster" bölümü. Açıklama değiştiyse kaç farklı hali
  görüldüğü de yazılır.
- Gerçek modelle deneme (qwen2.5:7b): taksi geçmişi, tramer, iki değişen parça, lokal boya, şanzıman revizyonu,
  motor beyanı ve airbag bulgularının hepsi doğru çıktı. Bir ilan ~4 sn sürdü. Özet okunur durumda, ancak tramer
  gibi bazı ayrıntıları atlayabiliyor; esas bilgi bulgulardır.

## Aşama 2 sonucu (feature/listing-photo-analysis)

- **Fotoğraf listesi:** Detay taraması, sayfadaki fotoğraf adreslerini `ilan_fotograflari` tablosuna yazar (geçiş
  0016). Analiz bu adımda çalışmaz.
  - arabam: yalnızca ilanın kendi numarasını taşıyan fotoğraflar alınır (benzer ilan fotoğrafları elenir), 1920x1080
    boyutunda, en çok 40 adet.
  - sahibinden: sayfada bulunan en büyük sürüm alınır. Bu taraf gerçek bir sayfayla denenmedi, çünkü sahibinden
    otomatik tarayıcıya doğrulama sayfası gösteriyor.
  - Sayfadan kalkan fotoğraf silinmez, "pasif" olarak işaretlenir.
- **Analiz:** İlan detayındaki "Fotoğrafları analiz et" düğmesi, analizi arka planda başlatır. Aynı anda yalnızca bir
  analiz çalışır.
  - Her fotoğraf 512 px'te sınıflandırılır. Ekspertiz raporu ve tramer ekranı ayrıca 1536 px'te okunur. Model
    `qwen3-vl:8b-instruct`.
  - Fotoğraflar diske yazılmaz, yalnızca bellekte işlenir. Şasi no ve plaka şemada istenmez, cevapta gelse de saklanmaz.
  - Görsel model kapalıysa analiz durur, kalan fotoğraflar beklemede kalır. Tek bir fotoğrafın hatası diğerlerini durdurmaz.
- **Ekspertiz istemi:** Şemadaki durum etiketle ("İŞLEM GÖRMÜŞ BOYANMIŞ", "DEĞİŞMİŞ") ya da renkle gösterilir.
  - İlk istem renk açıklamasına yönlendiriyordu; 13 parçanın 13'ü "değişen" okundu (2/13).
  - Etiketi açıkça anlatan istemle 12/13 doğru (tavan yine kaçtı).
  - 9'dan fazla parça "değişen" okunursa sonuç şüpheli sayılır ve "okunamadı" gösterilir.
- **Canlı deneme:** 6 ilan, 133 fotoğraf. Fotoğraf başına ortalama ~3 saniye (indirme dahil); 40 fotoğraflı ilan
  ~2 dakika.
  - Sınıflandırmada yanlış belge alarmı çıkmadı.
  - Tramer ekranı doğru okundu: 650,68 + 553,21 = 1.203,89 TL.
- **Arayüz:** "Fotoğraflardan okunanlar" bölümü. Ekspertizde hasarlı parçalar, tramerde kayıtlar ve toplam gösterilir;
  sınıf sayıları ve fotoğraf bağlantıları da yer alır. Analiz sürerken sayfa kendini yeniler.
- **Bu aşamada yapılmayanlar:**
  - Ekspertiz ve tramer okumaları hasar birleştirmesine ve sınıfa henüz girmiyor (Aşama 3).
  - Otomatik kuyruk ve eski ilanlar Aşama 6'da. Fotoğraf listesi, ilan ilk kez detay taramasından geçtiğinde oluşur.

## Aşama 3 sonucu (feature/unified-risk-profile)

- **Risk profili:** `app/risk.py`, `ilanlar.risk` sütununda saklanır (geçiş 0017; mevcut ilanlar geçişte hesaplanır).
  - Kaynaklar konu konu tutulur: site, açıklama (metin analizi ve alıntılı bulgular), ekspertiz görseli, tramer görseli.
  - Konular: 13 parça, tramer, ağır hasar, kullanım (taksi/ticari/kiralık/hususi), notlar (airbag, motor, şanzıman, km).
  - Değer kaynakların en kötüsüdür. Dayanak ve güven öncelikten gelir: belge > site > açıklama. Açıklamanın güveni "orta".
  - Kaynaklar ayrışırsa çelişki gerekçesiyle yazılır ("Kaput: ekspertiz görseli: değişen, site: orijinal").
  - Tramerde görseldeki kuruşlu toplam ile sitedeki yuvarlak tutar aynı sayılır (%5 ya da 100 TL pay).
  - Hiçbir kaynağın bilgi vermediği parça "belirsiz" kalır. "Hasarsız" ancak 13 parçanın hepsi biliniyorsa çıkar.
  - Parçası belli olmayan hasar ("birkaç parça önemsiz boya") ayrı listelenir ve aracı hasarsız saydırmaz.
- **Ne zaman yenilenir:** Site hasarı ya da açıklama analizi değişince (`hasar.guncelle`) ve fotoğraf analizinde
  bir belge okununca.
- **Canlı veri kopyasında:** 253 profilin 242'si eski hasar sınıfıyla aynı. Farklı olan 11 ilanda eski sınıf
  "bilinmiyor", yeni sınıf açıklamadaki parçası belirsiz boya/değişen yüzünden "boyalı" ya da "değişenli".
  25 ilanda kaynaklar arası çelişki var.
- **API:** İlan detayında `risk`. Arayüz ve sıralama Aşama 4'te.

## Aşama 4 sonucu (feature/risk-badges-ranking)

- **Sınıf profilden:** `risk.sinif`: ağır hasar > taksi/ticari/kiralık geçmişi (yeni "ticari" sınıfı) > değişenli > boyalı
  > hasarsız; bilgi yoksa "bilinmiyor". Model sayfasının fırsat sıralaması ilanları bu sınıfa göre karşılaştırır;
  taksi/ticari/kiralık geçmişli araçlar yalnız kendi aralarında kıyaslanır. Profil yoksa eski birleşik hasar kullanılır.
- **Hasar profilden:** Kartın hasar satırı, hasar tercihi ihlalleri ve "gizle" profilden hesaplanır (`risk.etkin_hasar`).
  Ekspertiz görselinde bulunan değişen parça artık tercihleri tetikler.
- **Kart rozetleri:** Hasar satırının kapsamadığı riskler gösterilir. Bunlar ağır hasar, taksi/ticari/kiralık geçmişi,
  airbag/motor/şanzıman işlemi, belgeden okunduğu bilgisi ve kaynak çelişkisi. Üzerine gelince alıntı ya da çelişki görünür.
- **İlan detayı:** "Risk profili" bölümü sınıfı ve bilinen parça sayısını gösterir. Parça, tramer, ağır hasar ve
  kullanım için dayanak kaynağı ve güven yazılır. Notlar ve çelişkiler alıntılarıyla listelenir.
- Profil sürümü 2'ye çıktı: site ve açıklamanın "diğer" kalemleri profile girdi. Geçiş 0018 tüm profilleri yeniden hesaplar.
- **Ana sayfa notu:** `feature/dashboard-overview` dalındaki `app/rozetler.py` kendi rozetlerini üretiyor. Dallar
  birleşince ana sayfa `risk.rozetler` ve `risk.etkin_hasar` ile beslenmeli.

## Aşama 5 durumu (feature/risk-accuracy-evaluation): altyapı hazır, karar İsmail'de

- **Seçim:** `uv run python -m app.dogruluk sec` 40 ilanlık seti seçer. Önce belge görseli okunanlar, sonra çelişkili ve
  taksi/ticari/kiralık bulgulu ilanlar gelir. Her ilan için profilden ön etiket üretilir ve
  `backend/data/dogruluk_etiketleri.json` dosyasına yazılır (git dışı). Dosya varsa ezilmez.
- **Ölçüm:** `uv run python -m app.dogruluk olc` onaylı etiketlerle profilin güncel hâlini karşılaştırır. Ölçülenler:
  parça doğruluğu, değişen duyarlılığı, tramer duyarlılığı, taksi/ticari/kiralık ve çelişki tespitinin
  duyarlılık/kesinliği. Ayrıca hata listesi verir.
- **Bekleyen (İsmail):**
  1. Etiketleri ilanları açarak düzeltmek ve `"onaylandi": true` yapmak.
  2. Kabul eşiklerini belirlemek.
- **Şu anki engel:** Canlı veride fotoğrafı analiz edilmiş ilan yok (0/15 belgeli). Belgeli ilanlar Aşama 6'daki
  kuyrukla ya da elle "Fotoğrafları analiz et" ile oluşur.

## Aşama 6 sonucu (feature/analysis-queue-backfill)

- **Kuyruk** (`app/analiz_kuyrugu.py`) ayrı bir tablo değil; bekleyen iş veriden okunur:
  - analiz bekleyen ya da eski sürümle analiz edilmiş aktif fotoğraflar,
  - ham metni saklı olan ama analiz sürümü eski açıklamalar,
  - eski sürümlü ya da hiç hesaplanmamış risk profilleri.
- **Öncelik:** Önce yayında olan ve ilgilenilen ilanlar gelir, en yeni detaylı olan başta. Ardından kalkmış,
  ilgilenilmeyen ve satılan ilanlar geriye dönük, düşük öncelikle işlenir.
- **Çalışma:** Zamanlayıcı kuyruğu 15 dakikada bir, tek örnek olarak ve en fazla 12 dakika çalıştırır.
  - Tarama sürerken çalışmaz, çünkü ekran kartı ve metin modeli taramayla paylaşılıyor.
  - Metin ya da görsel model kapalıysa durur ve nedenini `son_calisma`ya yazar.
  - Fotoğraf analiziyle aynı kilidi kullanır, yani elle başlatılan analizle çakışmaz.
- **Ayar:** `OTOMATIK_ANALIZ=false` ile kapatılır (varsayılan açık).
- **API:** `GET /api/analiz/kuyruk` ve `POST /api/analiz/kuyruk/calistir` (tarama ya da başka analiz sürüyorsa 409).
- **Arayüz:** Taramalar sayfasında "Analiz kuyruğu" kartı bekleyenleri ve son çalışmanın durma nedenini gösterir;
  "Şimdi çalıştır" düğmesi vardır.
- **Kapsam dışı:** HTML ayrıca saklanmıyor. Tarama zaten ham açıklamayı (aciklama_surumleri) ve fotoğraf listesini
  (ilan_fotograflari) kaydediyor; yeniden analiz için bu ikisi yetiyor. Ham metni saklanmadan önce analiz edilmiş
  açıklamalar, ilanın bir sonraki detay taramasında yenilenir.
