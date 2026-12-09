# Web Arayüzü Yenileme Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Next.js web arayüzünü telefon öncelikli, özellik bazlı modüler bir mimariye taşımak ve onaylanan görsel dille (Barlow, sinyal sarısı, piyasa göstergesi) yeniden tasarlamak; hiçbir mevcut özellik kaybolmadan.

**Architecture:** `web/src/` altında `app/` (ince sayfalar), `features/<alan>/` (api, types, hooks, components, index.ts) ve `shared/` (ui, api, lib, layout). Veri tarayıcıda TanStack Query ile `/api` proxy'si üzerinden. Geçişte eski kod `src/legacy/` altında çalışır, her görev bir alanı taşır, son görev `legacy`yi siler. Backend'e iki küçük ekleme: ilan listesi filtreleri ve `/api/panel`.

**Tech Stack:** Next.js 16.5 (App Router), React 19.3, TypeScript, Tailwind CSS 4, TanStack Query 5, lucide-react, @fontsource (Barlow, Barlow Semi Condensed), Recharts (mevcut), Vitest + Testing Library + jsdom; backend FastAPI + pytest.

**Spec:** `docs/superpowers/specs/2026-12-10-arayuz-yenileme-design.md`

## Global Constraints

- Renkler, yazı tipleri, köşe yarıçapları ve piyasa göstergesi formülü spec'teki "Görsel dil" bölümündeki değerlerle birebir.
- Kırılım: telefon < 1024 px (alt menü), bilgisayar ≥ 1024 px (248 px sol menü).
- Dokunma hedefleri ≥ 44 px; telefonda (390 px) yatay kaydırma yok.
- Koyu tema yalnızca `prefers-color-scheme` ile.
- Derleme internetsiz çalışmalı: yazı tipleri `@fontsource`, `next/font/google` kullanılmaz.
- `public/sw.js`, push aboneliği, `app/manifest.ts`, `/api/[...yol]` proxy'si davranışça korunur.
- İçe aktarma kuralı: başka özellik ya da `app/` → yalnızca `@/features/x` (index.ts). `shared/` → `features/` içe aktarmaz.
- Metinler düz Türkçe, cümle düzeninde; tamamı büyük harf etiket yok; düğme ne yaptığını söyler.
- Dosyalar LF satır sonu. Commit mesajlarında Claude/Co-Authored-By etiketi yok.
- Web doğrulaması: `cd web && npm test && npm run lint && npm run build`. Backend: `uv run --directory backend pytest -q`.
- Next 16 API'si eğitim verisinden farklı olabilir: `web/AGENTS.md` gereği ilgili rehber `node_modules/next/dist/docs/` altından okunur (özellikle `src` dizini, `useSearchParams` + Suspense, PostCSS).

## Review Focus

1. Değerlemesi olmayan ilan (sapma/adil null): gösterge yerine "Piyasa değeri için N/30 ilan" ya da hiç gösterge; NaN konum yok. → Task 3/4 testleri.
2. Uzun model adı ve 390 px genişlik: kart taşmaz, başlık iki satırda kesilir. → Task 6 ekran kontrolü.
3. API hatası / boş liste: her ekran boş durumda ne yapılacağını söyler, hata metni gösterilir (ör. 409 "Yine de tara"). → Task 3 istemci testi, Task 9/10 testleri.
4. URL filtre durumu: yenile/geri tuşu aynı filtreyi verir; geçersiz parametre varsayılana düşer. → Task 6 `filtreyiOku/filtreyiYaz` testleri.
5. Koyu temada okunabilirlik (soluk yazı, gösterge yeşili, plaka). → Task 12 koyu ekran görüntüleri.

---

### Task 1: İlan listesi filtreleri (backend)

**Files:**
- Modify: `backend/app/api/ilanlar.py` (`listele`)
- Test: `backend/tests/test_api.py`

**Interfaces:**
- Produces: `GET /api/ilanlar?durum=yeni|dusen|firsat&q=<metin>`; diğer parametreler aynı.

- [ ] **Step 1: Failing tests** — `test_ilan_durum_filtresi` ve `test_ilan_metin_aramasi`:
  - `ilan_ekle` ile üç ilan: biri `ilk=gorulme=datetime.now(timezone.utc)` (yeni), biri 3 gün önce görülmüş ve `fiyatlar=[(3 gün önce, 500000), (dün, 450000)]`, `fiyat=450000` (düşen), biri 3 gün önce ve fiyat sabit.
  - `durum=yeni` → yalnızca yeni; `durum=dusen` → yalnızca düşen; `toplam` buna göre.
  - `firsat`: `pazar_ekle(session, 35)` + %30 ucuz ilan + `degerleme.degerle(session)` → `durum=firsat` yalnızca sapma ≤ −8 olanları döndürür (hepsinin `sapma_yuzde <= -8`).
  - `q=izmir` (il="İzmir") ve `q=clio` büyük/küçük harf duyarsız eşleşir; `q=<kaynak_ilan_no>` tam eşleşir; geçersiz `durum=xyz` → 422.
- [ ] **Step 2:** `uv run --directory backend pytest -q tests/test_api.py -k "durum or metin"` → FAIL (422/fazla sonuç).
- [ ] **Step 3: Implement** — `durum: Literal["yeni","dusen","firsat"] | None = None`, `q: str | None = None`. `yeni`: `Ilan.ilk_gorulme >= simdi - YENI_SURESI`; `dusen`: `Ilan.son_fiyat < ilk.c.ilk_fiyat`; `firsat`: `Degerleme.sapma_yuzde <= ozet.FIRSAT_SINIRI`. `q`: `or_(Ilan.model_adi.ilike(f"%{q}%"), Ilan.il.ilike(...), Ilan.ilce.ilike(...), Ilan.kaynak_ilan_no == q.strip())`; Türkçe İ/ı için `q` hem olduğu gibi hem `tr_kucuk(q)` ile denenir (`İzmir`/`izmir`). `toplam` filtrelerden sonra sayılır.
- [ ] **Step 4:** aynı komut → PASS; tüm suite PASS.
- [ ] **Step 5: Commit** `feat(api): ilan listesinde durum ve metin filtresi`

### Task 2: Ana sayfa özeti `/api/panel` (backend)

**Files:**
- Create: `backend/app/api/panel.py`; Modify: `backend/app/main.py` (router), `backend/app/semalar.py` (`PanelCikti`, `SonrakiTarama`)
- Test: `backend/tests/test_panel.py`

**Interfaces:**
- Consumes: Task 1 filtre ifadeleri (ortak yardımcıya çıkar: `ilanlar.durum_kosulu(durum, ilk, simdi)`), `ilanlar._ozet_alanlari`, `TaramaIsiCikti`, zamanlayıcı işleri.
- Produces: `GET /api/panel` → `PanelCikti{yeni_sayisi:int, dusen_sayisi:int, firsat_sayisi:int, dusenler:list[IlanOzet] (≤5, en çok düşen önce), yeniler:list[IlanOzet] (≤8, en yeni önce), aktif_tarama:TaramaIsiCikti|None, sonraki_tarama:SonrakiTarama|None}`; `SonrakiTarama{arama_adi:str, zaman:datetime, mod:str}`.

- [ ] **Step 1: Failing tests** — `test_panel_sayilar_ve_listeler` (Task 1'deki üç ilan + ilgilenmiyorum işaretli bir yeni ilan: sayılmaz; `yeni_sayisi==1`, `dusen_sayisi==1`, `dusenler[0]["dusus_yuzde"]==10.0`), `test_panel_aktif_tarama` (`TaramaIsi(durum="calisiyor")` → `aktif_tarama.id`; yoksa `None`), `test_panel_sonraki_tarama` (otomatik aramaya program satırı → `sonraki_tarama.arama_adi`, `zaman` gelecekte; otomatik arama yoksa `None`).
- [ ] **Step 2:** `uv run --directory backend pytest -q tests/test_panel.py` → FAIL (404).
- [ ] **Step 3: Implement** — sonraki tarama: aktif+otomatik aramaların her program satırı için `CronTrigger(...).get_next_fire_time(None, simdi)` en küçüğü (zamanlayıcı nesnesine bağımlı olma). `aktif_tarama`: `durum in sira.AKTIF` olan en eski iş.
- [ ] **Step 4:** PASS; tüm suite PASS.
- [ ] **Step 5: Commit** `feat(api): ana sayfa özeti`

### Task 3: Web temeli — src düzeni, Tailwind, yazı tipleri, test altyapısı, veri katmanı

**Files:**
- Move: `web/app` → `web/src/app`; `web/components` → `web/src/legacy/components`; `web/lib` → `web/src/legacy/lib` (içe aktarmalar `@/legacy/...` olarak güncellenir)
- Modify: `web/tsconfig.json` (`"@/*": ["./src/*"]`), `web/package.json`, `web/eslint.config.mjs` (gerekirse), `web/Dockerfile` (src kopyası)
- Create: `web/postcss.config.mjs`, `web/vitest.config.ts`, `web/src/test/setup.ts`, `web/src/styles/globals.css`, `web/src/shared/api/istemci.ts`, `web/src/shared/api/sorgu.tsx`, `web/src/shared/lib/bicim.ts`, `web/src/shared/lib/piyasa.ts`, `web/src/shared/lib/cn.ts`
- Test: `web/src/shared/lib/bicim.test.ts`, `web/src/shared/lib/piyasa.test.ts`, `web/src/shared/api/istemci.test.ts`

**Interfaces:**
- Produces:
  - `api<T>(yol: string, init?: RequestInit): Promise<T>`; `class ApiHatasi extends Error { durum: number; govde: unknown }` (mesaj: `detail` metni).
  - `SorguSaglayici({children})` (QueryClient: `staleTime: 30_000`, `refetchOnWindowFocus: true`, `retry: 1`).
  - `tl(n)`, `km(n)`, `sayi(n)`, `tarihSaat(s)`, `goreceZaman(s, simdi?)` ("3 dk önce", "dün 22:41").
  - `piyasaKonumu(sapma: number): number` (= clamp(50 + sapma×2.5, 2, 98)); `piyasaSinifi(sapma): "ucuz"|"pahali"|"notr"` (≤−5 / ≥5); `piyasaMetni(sapma): string` ("Piyasanın %11 altında" / "%4 üstünde" / "Piyasa değerinde" when |sapma|<1).
  - `cn(...siniflar)`.
  - CSS değişkenleri ve Tailwind renk adları: `zemin, kart, yazi, soluk, cizgi, sinyal, sinyal-yazi, dusus, dusus-zemin, plaka, turuncu, turuncu-zemin, kirmizi, ray, ucuz-bolge`; yazı tipi sınıfları `font-govde`, `font-baslik`.

- [ ] **Step 1:** Next 16 rehberinden `src` dizini, PostCSS/Tailwind ve test (Vitest) sayfalarını oku; dosya taşımasını `git mv` ile yap; `@/components/` → `@/legacy/components/`, `@/lib/` → `@/legacy/lib/` değiştir; `npm run build` → başarılı (davranış değişmedi).
- [ ] **Step 2:** Paketleri kur: `tailwindcss @tailwindcss/postcss @tanstack/react-query lucide-react @fontsource/barlow @fontsource/barlow-semi-condensed`, dev: `vitest @vitejs/plugin-react jsdom @testing-library/react @testing-library/user-event @testing-library/jest-dom`; `"test": "vitest run"`.
- [ ] **Step 3: Failing tests** —
  - `tl(458000) === "458.000 ₺"`, `tl(null) === "—"`, `km(201000) === "201.000 km"`.
  - `piyasaKonumu(0)===50`, `(-11)===22.5`, `(-40)===2`, `(40)===98`; `piyasaSinifi(-5)==="ucuz"`, `(4.9)==="notr"`, `(5)==="pahali"`; `piyasaMetni(-11.4)==="Piyasanın %11 altında"`, `(0.4)==="Piyasa değerinde"`.
  - `api` 409 `{"detail":"x","zorla_gerekli":true}` → `ApiHatasi` `durum===409`, `message==="x"`, `govde.zorla_gerekli===true` (fetch `vi.fn` ile sahte); 204 → `undefined`.
- [ ] **Step 4:** `npm test` → FAIL (modüller yok).
- [ ] **Step 5: Implement** yardımcılar, `globals.css` (`@import "tailwindcss"`, `:root` + `@media (prefers-color-scheme: dark)` değişkenleri, `@theme inline` eşlemeleri, `body` font/zemin), `layout.tsx`'e `@fontsource` CSS'leri (Barlow 400/500/600, Semi Condensed 500/600/700) ve `SorguSaglayici`. Eski `globals.css` legacy sayfalar için `src/legacy/legacy.css` olarak kalır ve layout'ta Tailwind'den sonra yüklenir.
- [ ] **Step 6:** `npm test && npm run lint && npm run build` → PASS.
- [ ] **Step 7: Commit** `refactor(web): src düzeni, Tailwind, test altyapısı, veri katmanı`

### Task 4: Ortak bileşen kütüphanesi `shared/ui`

**Files:**
- Create: `web/src/shared/ui/{Button,IconButton,Card,Chip,Badge,Plaka,Field,Tabs,Sheet,Progress,EmptyState,Skeleton,PiyasaGostergesi}.tsx`, `web/src/shared/ui/index.ts`
- Test: `web/src/shared/ui/ui.test.tsx`

**Interfaces:**
- Produces (props):
  - `Button({varyant?: "birincil"|"ikincil"|"hayalet"|"tehlike", boyut?: "orta"|"buyuk", yukleniyor?, ...button})`; `IconButton({etiket: string, aktif?, ...button})` (aria-label = etiket, 44×44).
  - `Card({as?, className, children})`; `Chip({aktif, sayi?, onClick, children})` (aria-pressed); `ChipGrubu` (yatay kaydırmalı).
  - `Badge({ton: "yeni"|"dusus"|"dikkat"|"notr"})`; `Plaka({kaynak: "arabam"|"sahibinden"})` ("TR" şeridi + ad).
  - `Field({etiket, ipucu?, hata?, children})`, `Input`, `Select`, `Checkbox`, `Textarea` (tutarlı stil).
  - `Tabs({sekmeler: {anahtar, ad}[], secili, onSec})` (role=tablist/tab, aria-selected).
  - `Sheet({acik, onKapat, baslik, children})` (alttan açılan, Esc ve arka plan tıklaması kapatır, odak içeride).
  - `Progress({oran: 0..1})`; `EmptyState({baslik, aciklama, eylem?})`; `Skeleton`.
  - `PiyasaGostergesi({sapma: number|null, adil: number|null, orneklem?: number|null, gereken?: number, kucuk?: boolean})`.

- [ ] **Step 1: Failing tests** — Chip `aria-pressed` ve tıklama; Tabs ok/tık ile `onSec("fiyat")`; Sheet Esc → `onKapat` çağrılır, kapalıyken içerik yok; Plaka "TR" ve "arabam" metni; PiyasaGostergesi `sapma=-11` → "Piyasanın %11 altında" + "adil 445.000 ₺" + nokta `left: 22.5%`; `sapma=null, orneklem=12, gereken=30` → "Piyasa değeri için 12/30 ilan" ve nokta yok; IconButton erişilebilir adı.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — spec görsel değerleri; `focus-visible` halkası; `prefers-reduced-motion` ile Sheet animasyonu kapanır.
- [ ] **Step 4:** `npm test && npm run lint` → PASS.
- [ ] **Step 5: Commit** `feat(web): ortak bileşen kütüphanesi`

### Task 5: Uygulama kabuğu ve gezinme

**Files:**
- Create: `web/src/shared/layout/{menu.ts,AppShell.tsx,SolMenu.tsx,AltMenu.tsx,DigerSayfasi.tsx}`, `web/src/features/taramalar/{api.ts,types.ts,hooks.ts,components/AktifTaramaDurumu.tsx,index.ts}`
- Modify: `web/src/app/layout.tsx`, `web/src/app/manifest.ts` (tema rengi `#1C2630`)
- Test: `web/src/shared/layout/menu.test.ts`, `web/src/shared/layout/AppShell.test.tsx`

**Interfaces:**
- Produces:
  - `MENU: {grup: string|null, ogeler: {yol, ad, ikon: LucideIcon, alt?: boolean}[]}[]` — spec'teki gruplar ve sıra; `alt: true` olanlar telefonda alt çubukta (Ana sayfa `/`, İlanlar, Aramalar, Taramalar).
  - `aktifMi(yol: string, pathname: string): boolean` (`/` yalnız tam eşleşme; diğerleri önek: `/ilanlar/5` → İlanlar).
  - `AppShell({durum?: ReactNode, children})`.
  - `features/taramalar`: `useTaramalar(adet)`, `useAktifTarama()` (5 sn yenileme, aktif yoksa 30 sn), `taramaBaslat(...)`, türler `TaramaIsi`, `GenelTaramaAyarlari`, `SiteOturumu`, sabitler (`SITE_ADLARI`, `MOD_ADLARI`, `DURUM_ADLARI`, `CANLI_GORUNUM`, `GUN_ADLARI`) legacy'den buraya taşınır; `AktifTaramaDurumu({yerlesim: "yan"|"serit"})`.
- [ ] **Step 1: Failing tests** — `aktifMi("/", "/ilanlar")===false`, `aktifMi("/ilanlar","/ilanlar/5")===true`; `MENU` alt çubukta tam 4 öğe + "Diğer" dışında kalanların sırası spec'le aynı; AppShell: "Diğer" düğmesi Sheet'i açar ve içinde "Piyasa", "Ayarlar" bağlantıları var; etkin bağlantıda `aria-current="page"`.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — telefonda alt çubuk `fixed bottom-0` + `env(safe-area-inset-bottom)`, içerik alt boşluğu; ≥1024 px sol menü; `layout.tsx`: `<AppShell durum={<AktifTaramaDurumu yerlesim="yan"/>}>`. Eski üst menü kaldırılır.
- [ ] **Step 4:** `npm test && npm run lint && npm run build` → PASS; telefon (390) ve bilgisayar (1440) ekran görüntüsü: menü doğru, legacy sayfalar kabuğun içinde açılıyor.
- [ ] **Step 5: Commit** `feat(web): uygulama kabuğu, sol menü ve alt sekme çubuğu`

### Task 6: İlanlar

**Files:**
- Create: `web/src/features/ilanlar/{api.ts,types.ts,hooks.ts,filtre.ts,components/{IlanlarEkrani,IlanKarti,IlanTablosu,IlanFiltreleri,IlgilenmiyorumMenusu}.tsx,index.ts}`
- Modify: `web/src/app/ilanlar/page.tsx`
- Delete: `web/src/legacy/components/IlanlarSayfasi.tsx` (kullanılmıyorsa `PiyasaRozeti` sonraki görevlerde)
- Test: `web/src/features/ilanlar/filtre.test.ts`, `web/src/features/ilanlar/IlanKarti.test.tsx`

**Interfaces:**
- Consumes: `shared/ui`, `shared/lib`, `GET /api/ilanlar` (Task 1), `GET /api/aramalar`, `PATCH /api/ilanlar/{id}`.
- Produces:
  - `type IlanFiltresi = {arama_id: number|null, durum: "yeni"|"dusen"|"firsat"|null, sadece_takip: boolean, kaynak: string|null, siralama: Siralama, q: string, ilgilenmiyorum_gizle: boolean}`; `filtreyiOku(p: URLSearchParams): IlanFiltresi` (geçersiz değer → varsayılan; varsayılan siralama `yeni`), `filtreyiYaz(f): string` (varsayılanları yazmaz).
  - `useIlanlar(f)` (`useInfiniteQuery`, sayfa başı 30, "Daha fazla göster"), `useIlanGuncelle()` (takip / ilgilenmiyorum + neden; iyimser güncelleme).
  - `IlanKarti({ilan, kompakt?})`, `IlanTablosu({ilanlar})` — panel ve diğer özellikler için `index.ts`'ten açılır.
  - Türler `IlanOzet`, `IlanListesi`, `Siralama`, `NEDENLER` buraya taşınır.
- [ ] **Step 1: Failing tests** — `filtreyiOku(new URLSearchParams("durum=dusen&siralama=xx"))` → `durum:"dusen", siralama:"yeni"`; `filtreyiYaz(varsayilan)===""`; gidiş-dönüş eşitliği. IlanKarti: düşüşlü ilan → "−%6" ve üstü çizili eski fiyat; `yeni` → "Yeni" rozeti; yıldız düğmesi `aria-pressed` takip durumunu yansıtır; `uymayan` dolu → "Tercihinize uymuyor"; `arac_ilan_sayisi>1` → "N ilan, aynı araç".
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — ekran: başlık + toplam, arama kutusu (300 ms gecikmeli URL yazımı), çipler (Tümü, Yeni, Fiyatı düşen, Fırsat, Takipte), sıralama `Select` (mevcut 8 seçenek; "Bana uygun" yalnızca kişisel puan varsa), arama ve kaynak seçimi "Filtreler" Sheet'inde (telefon) / araç çubuğunda (bilgisayar); kart ↔ tablo geçişi yalnız ≥1024 px, seçim `localStorage`. İlgilenmiyorum: neden seçtiren küçük menü (mevcut nedenler). `useSearchParams` için Suspense sınırı.
- [ ] **Step 4:** `npm test && npm run lint && npm run build` → PASS; ekran görüntüleri (390 ve 1440) taslakla uyumlu; uzun ad taşmıyor.
- [ ] **Step 5: Commit** `feat(web): ilanlar ekranı`

### Task 7: İlan detayı

**Files:**
- Create: `web/src/features/ilan-detay/{api.ts,types.ts,hooks.ts,components/{IlanDetayEkrani,FotoBaslik,FiyatBlogu,EylemCubugu,AciklamaBulgulari,SaticiSorulari,FiyatGecmisi,MaliyetSekmesi,PazarlikSekmesi,RaporBolumu,AyniAracBolumu}.tsx,index.ts}`
- Modify: `web/src/app/ilanlar/[id]/page.tsx`
- Delete (taşındıkça): legacy `IlanDetaySayfasi, IlanAnalizi, FiyatGrafigi, MaliyetKarti, PazarlikKarti, RaporKarti, AracKarti`
- Test: `web/src/features/ilan-detay/bulgular.test.ts`, `web/src/features/ilan-detay/IlanDetayEkrani.test.tsx`

**Interfaces:**
- Consumes: `GET/PATCH /api/ilanlar/{id}`, `/sorular`, `/sorular/ai`, `/maliyet`, `/pazarlik`, `/raporlar`, `/ayni-arac`, `DELETE /arac`, `POST /api/aciklamalar`; `IlanKarti`/türler `@/features/ilanlar`'dan.
- Produces: `bulgulariCikar(alanlar: AciklamaAlanlari): {ton: "iyi"|"dikkat"|"bilgi", baslik: string, ayrinti?: string}[]` (değişen yok → iyi; boyalı/değişen/tramer > 0 → dikkat; takas/acil/pazarlık → bilgi; bilinmeyen alan → "belirtilmemiş" bilgisi); `buyukFoto(url): string` (`240x180` → `800x600`).
- [ ] **Step 1: Failing tests** — `bulgulariCikar` örnekleri (boyali_parcalar 2 → "2 parça boyalı" dikkat; degisen_yok true → "Değişen parça yok" iyi; tramer_tutari 12500 → "Tramer 12.500 ₺" dikkat); `buyukFoto`; ekran: sekme değişince Maliyet içeriği görünür; "Takip et" → PATCH `{takip:true}` çağrılır; değerleme yetersizse gösterge yerine "12/30".
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — taslaktaki düzen: telefonda kenardan kenara foto + geri düğmesi, plaka + yayında gün, başlık, özellik satırı, fiyat bloğu, gösterge, sekmeler (Özet: açıklama bulguları + analiz et düğmesi, satıcıya sorulacaklar + AI ek sorular, aynı araç önerileri/ayırma, tramer/ekspertiz yorumu; Fiyat geçmişi: Recharts grafiği tema renkleriyle; Maliyet: yıllık km değiştirilebilir; Pazarlık). Telefonda altta sabit eylem çubuğu (İlgilenmiyorum, Takip et, sitede aç); bilgisayarda iki sütun (sol içerik, sağda yapışkan fiyat/eylem kartı). Mevcut bileşenlerdeki her eylem korunur.
- [ ] **Step 4:** `npm test && npm run lint && npm run build` → PASS; gerçek bir ilanla telefon/bilgisayar ekran görüntüsü.
- [ ] **Step 5: Commit** `feat(web): ilan detayı`

### Task 8: Ana sayfa

**Files:**
- Create: `web/src/features/panel/{api.ts,types.ts,hooks.ts,components/{PanelEkrani,OzetSayilari,YeniIlanSeridi}.tsx,index.ts}`
- Modify: `web/src/app/page.tsx` (yönlendirme yerine `PanelEkrani`)
- Test: `web/src/features/panel/PanelEkrani.test.tsx`

**Interfaces:**
- Consumes: `GET /api/panel` (Task 2), `IlanKarti` (`@/features/ilanlar`), `AktifTaramaDurumu` (`@/features/taramalar`).
- Produces: `usePanel()` (aktif tarama varken 5 sn, yoksa 60 sn yenileme).
- [ ] **Step 1: Failing tests** — verilen panel verisiyle: "12 yeni ilan", "3 fiyatı düştü", "2 piyasanın altında" sayıları bağlantı (`/ilanlar?durum=yeni` vb.); düşen yoksa "Bugün fiyatı düşen ilan yok" metni; aktif tarama yok + sonraki var → "Sonraki tarama: yarın 09:00, hızlı"; otomatik arama yok → "Otomatik tarama kapalı" ve `/aramalar` bağlantısı.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — taslak düzeni; başlık tarihi `Intl` ile ("10 Aralık Perşembe"); bilgisayarda iki sütun (sol: düşenler, sağ: yeni ilanlar ızgarası).
- [ ] **Step 4:** PASS + ekran görüntüleri.
- [ ] **Step 5: Commit** `feat(web): ana sayfa`

### Task 9: Aramalar

**Files:**
- Create: `web/src/features/aramalar/{api.ts,types.ts,hooks.ts,components/{AramalarEkrani,AramaKarti,AramaFormu,FiltreBolumu,SecimListesi,ProgramDuzenleyici,SerbestMetin}.tsx,index.ts}`, `web/src/features/taramalar/components/TaramaDugmeleri.tsx` (index'ten açılır)
- Modify: `web/src/app/aramalar/page.tsx`, `aramalar/[id]/page.tsx`, `aramalar/yeni/page.tsx`
- Delete: legacy `AramaFormu, ProgramDuzenleyici, TaramaDugmeleri`
- Test: `web/src/features/aramalar/program.test.ts`, `web/src/features/aramalar/AramaFormu.test.tsx`, `web/src/features/taramalar/TaramaDugmeleri.test.tsx`

**Interfaces:**
- Produces: `programOzeti(program: ProgramSatiri[]): string` (mevcut metin: "hafta içi 09:00 hızlı (arabam.com)"); `useAramalar()`, `useArama(id)`, `useAramaKaydet()`, `useAramaSil()`; türler `Arama`, `AramaGirdi`, `Filtreler`, `ProgramSatiri`, `AramaTaramaAyarlari`.
- [ ] **Step 1: Failing tests** — `programOzeti` (Pzt–Cum → "hafta içi", Cmt+Paz → "hafta sonu", karışık → "Pzt, Çar"); AramaFormu: otomatik kapalıyken program bölümü gizli ve hatırlatma saatleri görünür; açınca program satırı eklenebilir ve kaydet gövdesinde `program` var; TaramaDugmeleri: 409 `zorla_gerekli` → mesaj + "Yine de tara", ikinci basışta `zorla: true` gönderilir.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — form bölümleri kart olarak (Cümleyle anlat, Araç, Aralıklar, Özellikler, Site linkleri, Otomatik tarama, Bildirim); telefonda tek sütun ve altta yapışkan Kaydet; çoklu seçimler (marka, il, renk…) aranabilir seçim listesi; mevcut tüm alanlar ve önizleme linki korunur.
- [ ] **Step 4:** PASS + ekran görüntüleri.
- [ ] **Step 5: Commit** `feat(web): aramalar ve arama formu`

### Task 10: Taramalar ve Ayarlar

**Files:**
- Create: `web/src/features/taramalar/components/{TaramalarEkrani,IsKarti,TaramaGecmisi}.tsx`, `web/src/features/ayarlar/{api.ts,hooks.ts,components/{AyarlarEkrani,TaramaAyarFormu,SahibindenOturumu}.tsx,index.ts}`
- Modify: `web/src/app/taramalar/page.tsx`, `web/src/app/ayarlar/page.tsx`
- Delete: legacy `TaramaListesi, TaramaAyarlari`
- Test: `web/src/features/taramalar/IsKarti.test.tsx`, `web/src/features/ayarlar/TaramaAyarFormu.test.tsx`

**Interfaces:**
- Consumes: `features/taramalar` hook ve türleri (Task 5).
- [ ] **Step 1: Failing tests** — IsKarti: `kullanici_bekliyor` → "Devam" ve "Canlı görünümü aç" görünür, Devam → POST `/devam`; `calisiyor` → ilerleme metni ve İptal; geçmiş satırında sayaçlar. Ayar formu: değer değiştirip Kaydet → PUT gövdesi doğru; sessiz saatler eşitse "kapalı" ipucu.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — telefonda geçmiş kart listesi, bilgisayarda tablo.
- [ ] **Step 4:** PASS + ekran görüntüleri.
- [ ] **Step 5: Commit** `feat(web): taramalar ve ayarlar`

### Task 11: Diğer ekranlar — Piyasa, Kayıtlar, Maliyet, Satarsam, Özet, Tercihler

**Files:**
- Create: `web/src/features/{piyasa,kayitlar,maliyet,satici,ozet,tercihler}/{api.ts,types.ts,hooks.ts,components/*,index.ts}` (kayitlar: `BildirimAyari` + `SwKayit` buraya; maliyet: ayar formu)
- Modify: ilgili `web/src/app/*/page.tsx`
- Delete: legacy `PiyasaSayfasi, PiyasaRozeti, BildirimAyari, MaliyetAyarlariFormu, SaticiSayfasi, OzetSayfasi, TercihlerSayfasi, SwKayit`
- Test: `web/src/features/piyasa/egilim.test.ts`, `web/src/features/kayitlar/KayitListesi.test.tsx`, `web/src/features/tercihler/TercihlerEkrani.test.tsx`

**Interfaces:**
- Produces: `egilimMetni(ayda_yuzde: number|null): string` (mevcut piyasa yorum mantığı buraya saf fonksiyon olarak çıkar).
- [ ] **Step 1: Failing tests** — egilimMetni örnekleri (mevcut bileşendeki eşiklerle); kayıt listesi satırı "50 ilan okundu, 7 yeni, 2 fiyat düştü"; tercihler "Sıfırla" → DELETE çağrısı ve boş durum metni.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Implement** — grafikler tema renkleriyle; bildirim ayarı (izin, abone ol, deneme) aynen.
- [ ] **Step 4:** PASS + ekran görüntüleri.
- [ ] **Step 5: Commit** `feat(web): piyasa, kayıtlar, maliyet, satarsam, özet, tercihler`

### Task 12: Temizlik, doğrulama, belgeler

**Files:**
- Delete: `web/src/legacy/` (tamamı), eski CSS
- Modify: `web/Dockerfile` (gerekirse), `README.md` (arayüz bölümü, `npm test`), `web/README.md`
- Test: tüm suite

- [ ] **Step 1:** `grep -r "legacy" web/src` → boş; `grep -rn "style={{" web/src` → yalnızca dinamik değerler (gösterge konumu, ilerleme oranı).
- [ ] **Step 2:** İçe aktarma kuralı denetimi: `grep -rnE "@/features/[a-z-]+/" web/src` (index dışı derin içe aktarma) → yalnızca aynı özelliğin kendi dosyaları; `grep -rn "@/features" web/src/shared` → boş.
- [ ] **Step 3:** `cd web && npm test && npm run lint && npm run build`; backend suite; `docker compose up -d --build web api` → 4 servis ayakta, tüm sayfalar 200.
- [ ] **Step 4:** Ekran görüntüleri: her sayfa telefon 390 ve bilgisayar 1440; Ana sayfa, İlanlar, İlan detayı koyu temada (`emulateMedia colorScheme: dark`). Yatay kaydırma yok (`document.documentElement.scrollWidth <= 390`).
- [ ] **Step 5:** README güncelle; commit `docs: yeni arayüz`.
