# Faz 4 – Push bildirim: tasarım

9 Aralık 2026. PLAN.md Faz 4 (isteğe bağlı genişleme): yerel mobil uygulama, push bildirim, ek kaynaklar. Kullanıcı yokken benim seçimim: yalnızca **web push**.
- Yerel mobil uygulama yapılmaz: PWA (Faz 2) telefonda uygulama gibi açılıyor, web push ile bildirim de alır; ayrı uygulama bakım yükü getirir.
- Ek kaynaklar yapılmaz: her yeni site için sayfa yapısını gerçek sayfada doğrulamak gerekir (bot engeli yüzünden buradan yapılamıyor); kullanıcıyla birlikte yapılmalı.

## Web push
- Telegram'a giden her mesaj (kayıt özeti, bakma zamanı hatırlatması) abone olunan cihazlara da push bildirimi olarak gider. Telegram ayarlı değilse yalnız push.
- VAPID anahtarı ilk ihtiyaçta üretilir, veritabanında saklanır (`sistem_anahtarlari`). Konu (`sub`) `VAPID_KONU` ayarı, varsayılan `mailto:bildirim@araba-takip.invalid` (kullanıcının e-postası kullanılmaz).
- Abonelikler `push_abonelikleri` tablosunda (endpoint tekil). Push servisi 404/410 dönerse abonelik silinir.
- API: `GET /api/push/anahtar`, `POST /api/push/abonelik`, `DELETE /api/push/abonelik`, `POST /api/push/deneme`.
- Service worker: `push` olayında bildirim gösterir, tıklayınca `/ilanlar` (ya da bildirimdeki adres) açılır.
- Arayüz: Kayıtlar sayfasında "Bu cihazda bildirim al / kapat" ve "Deneme bildirimi gönder". Push yalnızca güvenli adreste çalışır: 127.0.0.1 ve Tailscale HTTPS adresi. iPhone'da önce ana ekrana eklenmeli (iOS 16.4+).
