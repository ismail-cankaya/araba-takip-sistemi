# Faz 3 – Asistan (devam): tasarım

9 Aralık 2026. Kaynak: PLAN.md Faz 3. Kullanıcı: "Sonraki fazları da limit bitene kadar yap." Kullanıcı yok; aşağıdaki seçimler benim çağrılarım.

## Özellikler
1. **Pazarlık asistanı** – ilan detayında açılış teklifi, hedef fiyat ve vazgeçme sınırı, gerekçeleriyle. Girdiler: piyasa değerlemesi (varsa), yayında kalma süresi, fiyat düşüş sayısı, açıklama analizi (acil, pazarlık, tramer/hasar). İndirim oranı kurallarla: taban %3; 30+ gün +%2, 60+ gün +%2 daha; acil +%2; pazarlık var +%1; tramer/hasar kaydı +%3; her fiyat düşüşü +%1 (en fazla 3); piyasanın üstündeyse fark kadar. Toplam en fazla %20. Açılış = hedef − %4, vazgeçme = hedefin yarı indirimi. Hepsi 1.000 TL'ye yuvarlanır.
2. **Satıcı modu** – kullanıcı kendi aracını (marka/model, yıl, km, vites, isteğe bağlı fiyat) girer. Aynı model ilanlarından tahmini piyasa değeri ve aralık; fiyat verilirse "kaç günde kalkar" tahmini: kalkmış ilanlardan (14 gündür görülmeyen) sapması en yakın 10 ilanın medyan yayında kalma süresi (en az 5 kalkmış ilan gerekir). "Kalktı" satıldı demek değildir; arayüzde yazılır.
3. **Tramer / ekspertiz yorumlama** – kullanıcı kendi aldığı tramer sorgu sonucunu veya ekspertiz raporu metnini ilan sayfasına yapıştırır. Plaka ve şasi numarası temizlenir, ham metin saklanmaz. Ollama JSON şemayla çıkarır (kayıtlar, toplam tramer, parça durumları, km), kurallar yorumlar: toplam tramerin araç fiyatına oranı, tavan/direk/şasi gibi yapısal parçalar, değişen parça sayısı, rapor km'si ile ilan km'si farkı. Ollama yoksa kural tabanlı yedek (tutar toplamı, parça anahtar sözcükleri).
4. **Ne zaman almalıyım** – piyasa sayfasında model için eğilim: son 8 haftanın haftalık medyanlarına doğrusal eğim (%/ay), ilan sayısı değişimi ve kısa yorum (düşüyor/yatay/yükseliyor). En az 6 haftalık veri yoksa "yetersiz veri". Mevsimsellik için en az bir yıllık veri gerekir; şimdilik yalnızca eğilim.

## Kapsam dışı
Faz 4 (yerel mobil uygulama, ek kaynaklar), kronik arıza veritabanı, sıfır araç zam takibi.
