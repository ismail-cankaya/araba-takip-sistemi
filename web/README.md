# Araba Fiyat Takip — web arayüzü

Next.js 16 (App Router), React 19, Tailwind CSS 4, TanStack Query, Recharts, lucide-react. Yazı tipleri Barlow ve Barlow Semi
Condensed (`@fontsource`, çevrimdışı).

## Komutlar

```bash
npm run dev     # geliştirme sunucusu (API_URL ile API adresi, varsayılan http://127.0.0.1:8000)
npm test        # Vitest + Testing Library
npm run lint    # ESLint
npm run build   # üretim derlemesi
```

## Yapı

```
src/
  app/          ince sayfa dosyaları; her biri bir özelliğin ekranını çizer
  features/<x>/ api.ts, types.ts, hooks.ts, components/, index.ts
  shared/
    ui/         Button, Card, Badge, Chip, Sheet, Tabs, PiyasaGostergesi, Plaka, …
    api/        fetch istemcisi (ApiHatasi) ve sorgu sağlayıcısı
    lib/        biçimlendirme (tl, km, göreli zaman), piyasa hesapları, cn
    layout/     AppShell, sol menü, alt sekme çubuğu, Diğer sayfası
  styles/       globals.css: renk değişkenleri (açık/koyu), Tailwind teması
```

Kurallar:

- Bir özellik başka bir özelliği yalnızca `@/features/<x>` (index.ts) üzerinden içe aktarır; `shared` hiçbir özelliği içe aktarmaz.
- Renkler CSS değişkenidir (`--zemin`, `--kart`, `--yazi`, `--plaka`, `--dusus`, `--kirmizi`, …) ve Tailwind'de aynı adla kullanılır
  (`bg-kart`, `text-soluk`). Koyu tema `prefers-color-scheme` ile gelir.
- Satır içi `style` yalnızca hesaplanan değerler için (gösterge konumu, ilerleme oranı).
- Sunucu verisi TanStack Query ile okunur; yazma işlemleri ilgili sorguları geçersiz kılar (ilan işaretleri iyimser güncellenir).
- `/api/*` istekleri `src/app/api/[...yol]` üzerinden backend'e aktarılır.
