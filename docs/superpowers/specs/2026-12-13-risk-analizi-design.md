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
