# Aynı aracı birleştirme — tasarım

## Amaç
Silinip yeniden yayınlanan ya da iki sitede birden duran aynı aracı tek kayıtta toplamak (PLAN.md
"Tekrar eşleştirme", `araclar` tablosu). Böylece fiyat geçmişi kopmaz, "yeni ilan" bildirimi boşuna gelmez,
"ilgilenmiyorum" işareti yeniden yayında kaybolmaz, piyasa modeli aynı aracı iki kez saymaz.

## Hedefler / hedef olmayanlar
- Otomatik birleştirme yalnızca kesin eşleşmede. Yanlış birleştirme, kaçırılan birleştirmeden daha kötüdür.
- Kesin olmayan benzerler ilan sayfasında "olası aynı araç" olarak önerilir, kullanıcı tek tıkla birleştirir.
- Kullanıcı birleştirmeyi "aynı araç değil" ile bozabilir; bozulan çift bir daha otomatik birleşmez.
- Hedef olmayan: fotoğraf karşılaştırma (fotoğraf indirmek gerekir), plaka/satıcı ile eşleştirme
  (bunlar saklanmıyor).

## Yaklaşımlar
1. **Kural tabanlı kesin eşleşme + elle onaylanan öneriler (seçilen).** Saklanan alanlarla yapılabilir.
2. Benzerlik puanı ve eşik: ayarlanması gerçek veri ister, yanlış birleştirme riski var.
3. Fotoğraf özeti (imagehash): en güçlü sinyal ama fotoğrafların sunucudan indirilmesi gerekir; şimdilik yok.

## Kesin eşleşme (otomatik)
Aynı marka, model, yıl, yakıt ve vites; iki tarafın km'si ≥ 5.000 ve aradaki fark ≤ 1.000 km; il ikisinde
de bilinir ve aynıdır; renk ve ilçe ikisinde de biliniyorsa aynıdır; ilanların görüldüğü dönemler arasında
en çok 60 gün vardır. Aday tek bir araca işaret etmiyorsa (birden çok farklı araç uyuyorsa) birleştirilmez.

## Olası eşleşme (öneri)
Aynı marka, model, yıl; km farkı ≤ 5.000 ya da %5; yakıt/vites/il/renk biliniyorsa çelişmez; en çok 5 öneri.

## Etkiler
- Kayıt: yeni ilan önceki bir araçla eşleşirse "yeni ilan" yerine "daha önce görülen araç" bölümünde bildirilir;
  fiyat önceki ilanın son fiyatından düşükse fiyat düşüşü sayılır. Önceki ilanın takip/ilgilenmiyorum
  işareti yeni ilana geçer.
- İlan sayfası: birleşik fiyat geçmişi, aynı aracın diğer ilanları, olası eşleşmeler, ayırma/birleştirme.
- Liste: "+N ilan" rozeti.
- Pazarlık ve sorular: yayın süresi ve fiyat düşüşleri aracın tüm ilanlarından hesaplanır.
- Değerleme, satıcı modu, piyasa eğilimi: her araç bir kez sayılır.
- Günlük özet: yeniden yayın "yeni ilan" sayılmaz.
- Gece işi: araca bağlanmamış ilanlar yeniden denenir (eski veri ve sırası karışık kayıtlar için).

## Veri
`araclar(id, olusturma)`, `ilanlar.arac_id` (boş olabilir), `arac_ayrimlari(ilan_a, ilan_b)` (a<b), göç 0007.
