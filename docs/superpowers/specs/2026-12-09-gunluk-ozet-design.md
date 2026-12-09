# Günlük özet — tasarım

## Amaç
PLAN.md'deki 6. adım: günün kayıtlarından tek bir özet çıkarıp Telegram ve push ile göndermek
("Bugün 14 yeni ilan var, 3'ü piyasanın %8+ altında, şu ilanda tramer kaydı açıklamada geçmiyor, sor").
Kayıt başına giden kısa bildirimler aynen kalır; özet günün tamamını ve tüm aramaları kapsar.

## Hedefler / hedef olmayanlar
- Hedef: sayılar ve ilan listesi her zaman kuralla, deterministik üretilir. Yapay zekâ yalnızca
  2-3 cümlelik "Yorum" ekler; yorum olmadan da özet eksiksizdir.
- Hedef: anahtar yoksa yerel Ollama, `ANTHROPIC_API_KEY` varsa bulut modeli yorum yazar.
- Hedef olmayan: geri bildirimden öğrenme, ilan birleştirme (ayrı işler).
- Anti-hedef: modelin uydurduğu bir sayının kullanıcıya gitmesi. Yorumdaki her sayı girdide yoksa
  yorum atılır.

## Yaklaşımlar
1. **Kural tabanlı gerçekler + modelden kısa yorum (seçilen).** Güvenilir, model kapalıyken de çalışır.
2. Tüm metni modele yazdırmak: daha akıcı ama 7B modelde sayı uydurma riski yüksek.
3. Yalnızca kural tabanlı metin: güvenli ama planın "gelişmiş AI rapor" maddesini karşılamaz.

## Tasarım
- `app/ozet.py`
  - `topla(session, gun, simdi) -> dict`: `gun` yerel (Europe/Istanbul) tarih.
    - `kayit`: o gün başarılı yakalama sayısı ve arama adları.
    - `yeni`: o gün ilk görülen ilan sayısı (ilgilenmiyorum hariç).
    - `firsatlar`: o gün görülen, sapması ≤ −8 olan ilanlar, en ucuzdan 5 tane.
    - `dusenler`: o gün fiyatı düşen ilanlar, en büyük yüzde düşüşten 5 tane.
    - Her ilan satırı `uyarilar` taşır: açıklama okunmadı / tramer bilgisi yok / tramer tutarı / ağır hasar /
      değişen parça / %15'ten ucuz ("neden bu kadar uygun, sorun").
  - `metin(veri, yorum) -> str`: Telegram'a uygun, uygulama içi linklerle (`/ilanlar/{id}`).
  - `yorum_uret(veri) -> (yorum|None, kaynak|None)`: bulut ya da Ollama; girdi kimliksiz ve linksiz;
    `sayilar_tutarli` denetimi.
  - `olustur(session, gun, simdi, gonder)`: kaydeder (gün başına tek satır, yeniden oluşturulursa üstüne yazar),
    o gün hiç başarılı kayıt yoksa göndermez.
- Tablo `gunluk_ozetler` (tarih PK, veri JSONB, metin, yorum, yorum_kaynagi, gonderildi, zaman), göç 0006.
- Ayar `GUNLUK_OZET_SAATI` (varsayılan `21:30`, boş bırakılırsa kapalı); APScheduler işi.
- API: `GET /api/ozetler` (son 30), `POST /api/ozetler` (`{"gonder": false}` ile bugünü yeniden oluştur).
- Web: `/ozet` sayfası, menüde "Özet"; son özetler ve "Bugünün özetini oluştur" düğmesi.

## Gizlilik
Bulut modeline yalnızca araç özellikleri, fiyatlar, sapmalar ve uyarılar gider; ilan linki, ilan no, satıcı,
açıklama metni, not gönderilmez.

## Kurucuya kalanlar
Metin biçimi, uyarı cümlelerinin tam hâli, web sayfasının görünümü.
