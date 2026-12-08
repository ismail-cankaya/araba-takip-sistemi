# Faz 2 – Analiz: tasarım

9 Aralık 2026. Kaynak: PLAN.md "Faz 2 – Analiz". Kullanıcı kararları (9 Aralık): Ollama yerelde kurulur (qwen2.5:7b, RTX 3070 Ti 8 GB); bulut AI anahtarsız da çalışır (ANTHROPIC_API_KEY sonra eklenir); faz bitince main'e birleştirilir ve push edilir. Kullanıcı süreç boyunca yoktu: aşağıdaki "karar" notları benim çağrılarım.

## Amaç

Faz 1'in biriktirdiği ilanlara "bu fiyat piyasaya göre nasıl, araçta ne sorun olabilir, satıcıya ne sormalıyım" cevaplarını eklemek. Telefondan da bakılabilmesi (PWA).

## Kapsam

1. **Adil piyasa değeri ve fırsat skoru.** Aynı marka+model ilanlarından (son 60 günde görülen, fiyat/yıl/km'si olan) `log(fiyat) ~ yıl + log(km) (+ otomatik vites)` regresyonu; aykırı değerler MAD ile atılıp yeniden uydurulur; aralık artık değerlerin %10–%90 dilimlerinden. **En az 30 ilan yoksa tahmin yok** (PLAN kuralı, `.env` ile değiştirilebilir). Sapma = (fiyat − adil) / adil. Sapma ≤ −%20 ise "çok ucuz: neden olabilir" uyarısı. Sonuçlar `degerlemeler` tablosunda; her başarılı kayıttan sonra etkilenen modeller ve her gece 04:00'te tümü yeniden hesaplanır. Telegram'daki yeni ilan satırına "piyasanın %9 altında" eklenir.
   - Karar: LightGBM yerine küçük doğrusal model. Gerekçe: model başına onlarca ilan var, ağaç modeli bu boyutta ezberler; PLAN da ilk sürüm için basit yöntemi öneriyor.
   - Uyarı (arayüzde): ilan fiyatı satış fiyatı değildir; adil değer ilan fiyatlarına göredir.
2. **Açıklama analizi (yerel LLM).** Kullanıcı bir ilanın detay sayfasını açıp eklentiye tıklar; eklenti yalnızca açıklama metnini gönderir. Sunucu telefon numaralarını siler, önce kural tabanlı çıkarım yapar (tramer tutarı, boyasız, değişensiz, takas, acil…), sonra Ollama'ya JSON şemasıyla sorar (sıcaklık 0). **Ham açıklama metni saklanmaz**; yalnızca çıkarılan alanlar ve metnin özeti (sha256, tekrar analizi önlemek için) saklanır. Ollama kapalıysa kural sonucu kalır, durum "hata" olarak işaretlenir ve arayüzden yeniden denenebilir.
   - Karar: sonuç `ilan_detaylari` tablosu (PLAN'daki `ilan_detay`).
3. **Satıcıya sorulacaklar.** Kural tabanlı liste her zaman (LPG ruhsat/tüp, yüksek km'de triger, tramer bilinmiyorsa tramer, fiyat düşüşü varsa pazarlık, uzun süredir yayında, piyasanın çok altında…). ANTHROPIC_API_KEY varsa arayüzdeki düğmeyle bulut modelinden ek sorular istenir; gönderilen tek şey araç özellikleri, fiyat istatistiği ve çıkarılmış alanlardır (açıklama metni, satıcı bilgisi, link gönderilmez). Yanıt `ai_yanitlari` tablosunda önbelleğe alınır.
4. **Piyasa panosu.** Marka+model seçilir: haftalık medyan ilan fiyatı (son 26 hafta, fiyat geçmişinden), aktif ilan sayısı, tahmini yayında kalma süresi (14 gündür görülmeyen ilanlar "muhtemelen kalktı" sayılır; yarı elle toplamada bu bir tahmindir ve öyle yazılır), yıl–fiyat dağılımı.
5. **PWA ve telefon.** Web uygulamasına manifest, simgeler, basit service worker ve dar ekran düzeni. Servisler yine yalnızca 127.0.0.1'e bağlı; telefondan erişim README'de Tailscale (`tailscale serve`) ile anlatılır. Karar: portları ağa açmamak (Faz 1 kuralı).

## Kapsam dışı

Kullanıcı geri bildiriminden öğrenme, tekrar ilan eşleştirme (fotoğraf benzerliği), günlük AI raporu, otomatik tarama (Faz 1 kararı: tarama yok, yarı elle toplama).

## Kısıtlar (Faz 1'den aynen)

Kişisel kullanım; bot engeli aşılmaz; satıcı adı, telefon, plaka, galeri adı, ilan başlığı saklanmaz; ilan metni ve fotoğrafı yeniden yayınlanmaz; servisler yalnızca 127.0.0.1; gerçek ilan verisi commit edilmez; commit'lerde Claude etiketi yok.
