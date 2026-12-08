# Faz 3 – Toplam sahip olma maliyeti: tasarım

9 Aralık 2026. Kaynak: PLAN.md Faz 3. Kullanıcı kararı: Faz 3'e toplam sahip olma maliyetiyle başla; değerleri kullanıcı düzenleyebilsin. Kullanıcı yoktu; "karar" notları benim çağrılarım.

## Amaç
Bir ilanı alırsam yılda/ayda bana kaça mal olur sorusunu, ilanlar arasında karşılaştırılabilir biçimde cevaplamak.

## Kapsam
- İlan başına yıllık maliyet kalemleri: MTV, yakıt, trafik sigortası, kasko, bakım (yüksek km ve LPG ek bakımı dahil), muayene. Toplam, aylık ve km başı maliyet.
- **MTV:** 2026 tarifesi (Seri No: 58 MTV Genel Tebliği; kaynak alomaliye.com 31.12.2025). Model yılı 2017 ve öncesi için I/A tarifesi, 2018 ve sonrası için I tarifesinin en düşük değer dilimi (taşıt değeri daha yüksekse gerçek MTV daha yüksek olabilir; arayüzde belirtilir). Yaş = içinde bulunulan yıl − model yılı + 1. Motor hacmi ilan adından çıkarılır ("1.2 Joy" → 1200 cm³); çıkarılamazsa MTV "bilinmiyor".
- **Varsayılan değerler** (hepsi Maliyet ayarları sayfasından değiştirilebilir): yıllık 15.000 km; yakıt İstanbul 6 Aralık 2026 (benzin 72,70, motorin 91,50, LPG 46,50 TL/L); tüketim benzin 7,0, dizel 5,5, LPG 9,0, hibrit 4,5 L/100 km; LPG'li araçta yolun %10'u benzinle; trafik sigortası 12.000 TL, kasko araç değerinin %2,5'i, bakım 15.000 TL + 150.000 km üstünde 10.000 TL + LPG bakımı 3.000 TL, muayene 1.500 TL/yıl. Karar: sigorta/kasko/bakım tahmindir ve arayüzde "kendi teklifinizle güncelleyin" diye yazılır.
- Arayüz: ilan detayında maliyet kartı (yıllık km anında değiştirilebilir), /maliyet ayar sayfası.

## Kapsam dışı
Kronik arızalar (bulut AI soruları bunu zaten kapsıyor), değer kaybı (TL'de nominal değer çoğu zaman artıyor; varsayılan 0, ayarlanabilir), elektrikli araç şarj maliyeti.
