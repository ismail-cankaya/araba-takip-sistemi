# Web arayüzü yenileme — tasarım

Tarih: 2026-12-10 · Durum: onaylandı (taslak ekranlar 10 Aralık'ta kullanıcıya gösterildi, "gayet iyi, devam")

## Amaç ve neden

Site çalışıyor ama kişisel bir deneme projesi gibi görünüyor: 88 satırlık tek CSS dosyası, bileşenlerde ~130 satır içi stil, 10 bağlantılık düz üst menü, ana sayfa yok, ilanlar yoğun bir tablo. Kullanıcı siteyi **hem telefondan hem bilgisayardan** kullanıyor, **telefon öncelikli**. İstenen: modern ve profesyonel görünüm, **temiz, modüler, mimariye uygun React kodu**.

## Hedefler

- Telefon öncelikli, bilgisayarda genişleyen düzen. Telefonda alt sekme çubuğu, bilgisayarda gruplanmış sol menü.
- Yeni **Ana sayfa** (özet ekranı): çalışan tarama, bugünün sayıları, fiyatı düşenler, yeni ilanlar.
- İlanlar kart olarak; bilgisayarda kart ↔ tablo geçişi. Her kartta **piyasa göstergesi**.
- İlan detayı: büyük fotoğraf, fiyat + gösterge, sekmeler (Özet, Fiyat geçmişi, Maliyet, Pazarlık), telefonda altta sabit eylem çubuğu.
- Koyu tema, cihaz ayarına göre kendiliğinden.
- Özellik bazlı modüler kod, tek tasarım dili (`shared/ui`), tek veri katmanı (TanStack Query), testli yardımcılar ve bileşenler.

## Hedef olmayanlar

- Telegram (ayrı, en son iş).
- Yeni ürün özelliği. Yalnızca Ana sayfa ve ilan filtreleri (Yeni / Fiyatı düşen / Fırsat, metin araması) için küçük API eklemeleri yapılır.
- Eklenti (extension) arayüzü.

## Anti-hedefler (çalışsa bile başarısızlık sayılır)

- Mevcut bir özelliğin kaybolması (ör. ilgilenmiyorum nedeni, aynı araç ayırma, tramer yorumu, push bildirimi, program düzenleyici, serbest metinle arama).
- Telefonda yatay kaydırma, 44 px'ten küçük dokunma hedefleri.
- Docker imajının derlenememesi (ör. derleme sırasında internetten yazı tipi indirme).

## Yaklaşımlar

- **A — Mevcut Next.js projesini özellik bazlı mimariye taşımak (seçildi).** Docker, `/api` yönlendirmesi, PWA ve push aynen kalır; sayfalar tek tek taşınır, site hiçbir an bozuk kalmaz.
- B — Ayrı Vite + React SPA. Her şey yeniden yazılır, yeni sunucu konteyneri ve yönlendirme gerekir, push/PWA yeniden kurulur; A'ya göre kazancı az.
- Sadece görünümü boyamak: modüler/temiz kod isteğini karşılamadığı için elendi.

Kullanıcı A'yı seçti.

## Görsel dil (taslakta onaylanan)

- Yazı: **Barlow** (gövde), **Barlow Semi Condensed** (başlıklar, fiyatlar, sayılar). Otoyol tabelası kökenli; konuyla bağlantılı.
- Renkler (açık / koyu):
  - zemin `#ECEFF1` / `#11171D`, kart `#FFFFFF` / `#1A222A`, yazı `#1C2630` / `#E6EBEF`, soluk `#5E6B78` / `#93A1AE`, çizgi `#D9DEE3` / `#2A3540`
  - sinyal sarısı `#FFC21A` (yazısı `#3D2E00`): etkin sekme, "Yeni" rozeti, logo
  - düşüş yeşili `#11865A` / `#3CC48B` (zemin `#DDF3E8` / `#17372B`)
  - plaka mavisi `#1747A6` / `#6E9BFF`: bağlantılar, kaynak etiketi
  - turuncu `#B25E09` / `#F0A050` (zemin `#FCEBD7` / `#3A2A17`): dikkat, pahalı
  - kırmızı `#C0362C`: hata, silme
- Köşe: kart 16 px, fotoğraf 10 px, düğme 12 px, çip tam yuvarlak.
- **Piyasa göstergesi** sayfanın akılda kalan tek öğesi: ray −%20…+%20, orta çizgi adil değer, sol %37,5 yeşil bölge; nokta konumu `50 + sapma × 2,5` (%2–%98 arası sınırlı); sapma ≤ −5 yeşil, ≥ +5 turuncu, arası nötr. Altında "Piyasanın %11 altında" ve "adil 445.000 ₺". Değerleme yoksa gösterge yerine "Piyasa değeri için N/30 ilan" yazısı.
- Kaynak etiketi küçük Türk plakası: solda mavi "TR" şeridi, yanında `arabam` / `sahibinden`.
- Hareket yalnızca kullanıcı eylemine yanıt olarak (sekme, alt sayfa açılması); `prefers-reduced-motion` gözetilir.

## Düzen

- **Telefon (< 1024 px):** alt sekme çubuğu: Ana sayfa, İlanlar, Aramalar, Taramalar, Diğer. "Diğer" alttan açılan bir sayfa: Piyasa, Kayıtlar, Maliyet, Aracımı satarsam, Günlük özet, Tercihler, Ayarlar.
- **Bilgisayar (≥ 1024 px):** 248 px sol menü, gruplar: Takip (Ana sayfa, İlanlar, Piyasa) · Toplama (Aramalar, Taramalar, Kayıtlar) · Araçlar (Maliyet, Aracımı satarsam, Günlük özet) · ayırıcı · Tercihler, Ayarlar. Sol altta çalışan taramanın durumu.
- Menü tanımı tek bir yapılandırmada durur; iki gezinme bileşeni de ondan üretilir.

## Mimari

```
web/src/
  app/                 yalnızca yönlendirme: ince page.tsx dosyaları, layout, api proxy, manifest
  features/<alan>/     api.ts (istekler), types.ts, hooks.ts (TanStack Query), components/, testler
    panel, ilanlar, ilan-detay, aramalar, taramalar, piyasa, kayitlar, maliyet, satici, ozet, tercihler, ayarlar
  shared/
    ui/                Button, IconButton, Card, Chip, Badge, Plaka, Field/Input/Select/Checkbox, Tabs, Sheet, Progress, EmptyState, Skeleton
    api/               istemci (fetch + ApiHatasi), sorgu istemcisi
    lib/               biçimlendirme (TL, km, tarih), piyasa konumu, sınıf birleştirme
    layout/            AppShell, SolMenu, AltMenu, DigerSayfasi, menü yapılandırması
  styles/globals.css   Tailwind + renk değişkenleri (açık/koyu)
```

- Kural: her özellik dışarıya yalnızca `features/x/index.ts` üzerinden açılır; başka bir özellik ya da `app/` yalnızca bu dosyadan içe aktarır. Birden fazla özelliğin kullandığı görünüm parçaları `shared/`a çıkar. `shared/` hiçbir `features/` dosyasını içe aktarmaz (kabuk, tarama durumunu `app/layout.tsx`'ten bir yuva olarak alır).
- Sayfalar (`app/**/page.tsx`) yalnızca özelliğin ekran bileşenini döndürür.
- Veri: tarayıcıda TanStack Query, `/api` yönlendirmesi üzerinden. Yazma işlemleri `useMutation` ile; başarıda ilgili sorgular geçersiz kılınır. Çalışan tarama 5 sn'de bir yenilenir (bugünkü davranış).
- Liste filtreleri URL'de durur (paylaşılabilir, geri tuşu çalışır).

## API eklemeleri (backend)

- `GET /api/ilanlar`: `durum` (`yeni` | `dusen` | `firsat`) ve `q` (model adı / il / ilçe içinde geçen metin, ya da ilan no) parametreleri. `yeni` = ilk görülme son 24 saat (mevcut `YENI_SURESI`), `dusen` = son fiyat ilk fiyattan düşük, `firsat` = sapma ≤ −8 (`ozet.FIRSAT_SINIRI`).
- `GET /api/panel`: `{yeni_sayisi, dusen_sayisi, firsat_sayisi, dusenler: IlanOzet[≤5], yeniler: IlanOzet[≤8], aktif_tarama: TaramaIsi | null, sonraki_tarama: {arama_adi, zaman, mod} | null}`. İlgilenmiyorum işaretliler sayılmaz. Bugünkü "sayılar" son 24 saattir.

## Teknik kararlar (benim kararlarım)

- Tailwind CSS 4 (`@tailwindcss/postcss`), renkler CSS değişkeni; koyu tema `prefers-color-scheme` ile.
- Yazı tipleri `@fontsource` paketlerinden (derleme internetsiz çalışır).
- Simgeler `lucide-react`.
- Testler Vitest + Testing Library + jsdom; `npm test`. Saf yardımcılar ve bileşen davranışları test edilir; görünüm her sayfa için ekran görüntüsüyle (telefon 390 px, bilgisayar 1440 px, açık ve koyu) kontrol edilir.
- Mevcut `public/sw.js`, push, manifest korunur; tema rengi `#1C2630`'a güncellenir.
- Fotoğraflar: liste için 240×180, detayda aynı adresin `800x600` sürümü (arabam.com CDN'inde var).
- Geçiş sırasında eski bileşenler `src/legacy/` altında çalışmaya devam eder; her görev bir alanı taşır, son görev `legacy`yi siler.

## Builder'a kalanlar

- Bileşenlerin iç yapısı, Tailwind sınıfları, boş/yükleniyor/hata durumlarının metinleri (kurala uygun: ne olduğunu ve ne yapılacağını söyleyen, düz Türkçe).
- Tablo görünümünün sütunları (bugünkü tablodaki sütunlar).
