# Araba Fiyat Takip

sahibinden.com, arabam.com gibi sitelerdeki araba ilanlarını kendi kriterlerime göre her gün tarayan, fiyat geçmişini tutan, adil piyasa değeri ve fırsat skoru çıkaran kişisel bir sistem.

Ayrıntılı plan: [PLAN.md](PLAN.md) · Canlı doküman: https://claude.ai/artifact/TMPMAcaaCik8mPdjb9N4tY

## Kararlar

- **Kullanım:** sadece kişisel, ama özellik açısından kapsamlı (fiyat geçmişi, adil değer, fırsat skoru, açıklama analizi, pazarlık asistanı vb.). Başkalarına açmak hedef değil.
- **Tarama:** evdeki bilgisayarda çalışır; zamanlanmış otomatik tarama (ör. 09:00 ve 20:00) + "Şimdi tara" ile manuel tarama. Günde 1-2 tarama, insan hızında.
- **Sonuçlar:** bilgisayarda web panosu (Next.js); telefonda önce aynı uygulamanın PWA sürümü, gerekirse sonra yerel mobil uygulama.
- **Dış erişim:** Tailscale (port açmadan, sadece kendi cihazlarım).
- **Veri:** satıcı adı, telefon, plaka saklanmaz; ilan metni ve fotoğrafı başka yerde yayınlanmaz.

## Planlanan teknoloji

Python (Playwright, FastAPI, APScheduler) · PostgreSQL · Ollama (yerel LLM, ilan açıklamasından alan çıkarma) · LightGBM/CatBoost (adil fiyat) · bulut LLM (günlük rapor) · Telegram bildirimleri · Docker Compose.

## Durum

Planlama aşamasında; henüz kod yok. Sonraki adımlar PLAN.md'nin sonunda.
