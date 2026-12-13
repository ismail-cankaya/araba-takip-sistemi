# Marka Rehberi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menüde Araçlar grubuna marka → model → özet akışlı "Marka Rehberi" eklemek; mevcut Piyasa sayfasını bunun içine almak.

**Architecture:** Backend'de `app/piyasa.py` marka listesi ve yıl bantlarıyla genişler, yeni `app/rehber.py` hasar sınıfına göre fırsat ilanlarını hesaplar, ilan listesi marka/model/yıl filtresi alır. Web'de yeni `features/rehber` üç sayfayı (markalar, modeller, özet) sağlar. Eski Piyasa sayfası İsmail yeni bölümü elle deneyip onaylayana kadar yerinde kalır; silme, menüden çıkarma ve `/piyasa` yönlendirmesi ayrı son görevdir (Task 8).

**Tech Stack:** FastAPI + SQLAlchemy + PostgreSQL (pytest, `uv run pytest`), Next.js 16 + React Query + Recharts (vitest, eslint).

**Spec:** `docs/superpowers/specs/2026-12-13-marka-rehberi-design.md`

## Global Constraints
- Dal: `marka-rehberi`. Commit mesajlarına Claude etiketi/Co-Authored-By eklenmez.
- Arayüz metinleri Türkçe; kod adları mevcut Türkçe adlandırma düzeninde.
- Fırsat listesinde yüzde eşiği yok; sıralama `sinif_sapma_yuzde` artan. Sınıf başına en az örnek: `SINIF_MIN_ORNEK = 3` (altı listeye girmez). Sayfa boyu: `FIRSAT_SAYFA = 10`.
- Fiyat kategorileri (`sinif_sapma_yuzde`): `≤ -10` cok_uygun, `(-10, -3]` uygun, `(-3, 3)` piyasa, `[3, 10]` pahali, `> 10` cok_pahali.
- Az veri: `AZ_VERI = 5`. Yıl bandında `adet < 5` → `az_veri: true`; fırsat ilanında `sinif_orneklem < 5` ya da ilanın yılında `adet < 5` → `az_veri: true` + `az_veri_nedeni`. Arayüzde grafikte ve fırsat etiketinde "Az veri" uyarısı.
- Bantlar: alt çeyrek / %25–%75 / üst çeyrek, yayındaki tekil (aynı araç tek sayılır) ilanlar üzerinden.
- Web'de Next.js kodu yazmadan önce `web/node_modules/next/dist/docs/` içindeki ilgili rehber okunur (web/AGENTS.md).
- Her görev sonunda: `cd backend && uv run pytest` ve/veya `cd web && npm test && npm run lint`.

## Review Focus
1. Hiç yılı olmayan (`yil = None`) ilanlar: yıl bantlarına girmez, "Tüm yıllar" aralığını bozmaz → Task 1 testi.
2. Bir yılda 1–3 ilan: çeyrek hesaplanamaz; bantlar yerine yalnız en düşük/ortanca/en yüksek dönmeli, hata olmamalı → Task 1 testi.
3. Sınıfında 3'ten az ilan olan araç fırsat listesine girmemeli, 3–4 ilanlık sınıftakiler "az veri" işaretli girmeli; sayfalar arasında ilan tekrar etmemeli ya da atlanmamalı (eşit sapmada `son_fiyat`, sonra `id` ile kararlı sıra) → Task 2 testi.
4. Adreste olmayan marka/model (eski link): boş durum mesajı, 500 değil → Task 1 API testi + Task 5 boş durum.
5. Türkçe karakterli marka anahtarları URL'de (`/rehber/skoda/...`): anahtarlar zaten sade; `encodeURIComponent` ile yazılır → Task 5.

---

### Task 1: Piyasa API — marka listesi, marka filtreli modeller, yıl bantları

**Files:**
- Modify: `backend/app/piyasa.py` (`modeller`, `ozet`, yeni `markalar`, yeni `yil_bantlari`)
- Modify: `backend/app/api/piyasa.py` (yeni `/markalar`, `modeller`'e `marka_anahtar` sorgu parametresi, `PiyasaOzeti.yillar`)
- Test: `backend/tests/test_piyasa.py`

**Interfaces:**
- Produces: `piyasa.markalar(session) -> list[dict]` → `{marka, marka_anahtar, model_sayisi, adet}` (adete göre azalan).
- Produces: `piyasa.modeller(session, marka_anahtar: str | None = None)`.
- Produces: `piyasa.yil_bantlari(noktalar: list[tuple[int | None, int]]) -> list[dict]` → yıla göre artan
  `{yil, adet, en_dusuk, dusuk_ust: int|None, ortanca, yuksek_alt: int|None, en_yuksek, az_veri: bool}`; `dusuk_ust`/`yuksek_alt`
  = %25/%75 (`statistics.quantiles(n=4, method="inclusive")`), adet < 4 ise `None`. `yil=None` atlanır.
- Produces: `ozet(...)["yillar"]` = `yil_bantlari` (aktif ilanlardan). `GET /api/piyasa/markalar`.

- [ ] **Step 1: Failing tests**
  - `test_markalar`: `pazar` fixture ile `markalar(session) == [{"marka":"Renault","marka_anahtar":"renault","model_sayisi":1,"adet":4}, {"marka":"Fiat",...,"adet":1}]`.
  - `test_modeller_marka_filtresi`: `modeller(session, "fiat")` yalnız Egea döner.
  - `test_yil_bantlari`: `[(2010,100),(2010,200),(2010,300),(2010,400),(2010,500),(2012,900),(None,1)]` →
    2010: `en_dusuk=100, dusuk_ust=200, ortanca=300, yuksek_alt=400, en_yuksek=500, adet=5`; 2012: `adet=1, dusuk_ust=None, yuksek_alt=None, ortanca=900, az_veri=True`; 2010 `az_veri=False`; `None` yılı yok.
  - `test_api_markalar_ve_yillar`: `/api/piyasa/markalar` 200; `/api/piyasa?...clio` yanıtında `yillar[0]["yil"] == 2014`; bilinmeyen modelde `yillar == []`.
- [ ] **Step 2:** `cd backend && uv run pytest tests/test_piyasa.py -q` → yeni testler FAIL.
- [ ] **Step 3:** Fonksiyonları ve API modellerini (`MarkaSatiri`, `YilBandi`) ekle.
- [ ] **Step 4:** Aynı komut → PASS; ardından tüm `uv run pytest` PASS.
- [ ] **Step 5:** Commit `feat(piyasa): marka listesi ve yıla göre fiyat bantları`.

### Task 2: Hasar sınıfına göre fırsat sıralaması

**Files:**
- Create: `backend/app/rehber.py`
- Modify: `backend/app/api/piyasa.py` (yeni `GET /api/piyasa/firsatlar`)
- Modify: `backend/app/api/ilanlar.py` (`_ozet_alanlari` dışarıdan kullanılacak; ad değişmez)
- Test: `backend/tests/test_rehber.py`

**Interfaces:**
- Produces: `rehber.hasar_sinifi(h: dict | None) -> Literal["hasarsiz","boyali","degisenli","agir","bilinmiyor"]` (kurallar spec'te).
- Produces: `rehber.fiyat_kategorisi(sapma: float) -> Literal["cok_uygun","uygun","piyasa","pahali","cok_pahali"]` (sınırlar Global Constraints'te).
- Produces: `rehber.firsatlar(session, marka_anahtar, model_anahtar, sayfa=1, adet=FIRSAT_SAYFA, simdi=None) -> dict` →
  `{"ilanlar": [IlanOzet alanları + hasar_sinifi, sinif_sapma_yuzde, fiyat_kategorisi, sinif_orneklem, az_veri, az_veri_nedeni], "toplam": int, "not": str | None}`.
  Model uydurulamazsa (`ayarlar.degerleme_min_ornek` altı) `ilanlar=[]`, `toplam=0`, `not` açıklar.
- Produces: `GET /api/piyasa/firsatlar?marka_anahtar=&model_anahtar=&sayfa=1&adet=10` (`adet` 1–50).

Algoritma: aktif tekil ilanlar (`piyasa.ozet` ile aynı KALKTI kuralı) → `GrupModeli.uydur` → oran = fiyat/exp(log_tahmin);
sınıf ortanca oranı (sınıf adedi ≥ `SINIF_MIN_ORNEK`); `sinif_sapma = (oran/ortanca − 1)·100`, 1 ondalık.
Eşik yok: `agir`, `ilgilenmiyorum`, `satildi`, `hasar.gizli_idler(tercih)` ve küçük sınıflar hariç **hepsi** girer;
sıra `(sinif_sapma, son_fiyat, id)` artan; `toplam` = uygun ilan sayısı; dönen dilim `[(sayfa-1)·adet : sayfa·adet]`.
Hesap Python'da yapılır (bir modelde en çok birkaç yüz ilan), sayfalama dilimle.

- [ ] **Step 1: Failing tests** (`pazar_ekle` ile sentetik 40 ilanlık pazar):
  - `test_fiyat_kategorisi`: `-10→cok_uygun`, `-5→uygun`, `-3→uygun`, `0→piyasa`, `3→pahali`, `10→pahali`, `10.1→cok_pahali`.
  - `test_firsatlar_siralama_ve_sayfalama`: 40 ilanlık pazarda `toplam == 40`; 1. sayfa 10 ilan ve `sinif_sapma_yuzde` artan;
    1–4. sayfaların id'leri birleşince 40 farklı id (tekrar/atlama yok); 5. sayfa boş.
  - `test_esik_yok`: sınıf ortalamasından pahalı ilanlar da listede (son sayfada, `fiyat_kategorisi` "pahali"/"cok_pahali").
  - `test_hasar_sinifi`: `None→bilinmiyor`; `{"agir_hasar":True}→agir`; `{"parcalar":{"kaput":"degisen"}}→degisenli`;
    `{"parcalar":{"kaput":"lokal"}}→boyali`; `{"parcalar":{},"boyasiz":True,"degisensiz":True}→hasarsiz`;
    `{"parcalar":{},"boyasiz":False,"degisensiz":True}→bilinmiyor`.
  - `test_degisenli_kendi_sinifiyla_kiyaslanir`: 10 değişenli ilan normal fiyatın %80'inde, biri %70'inde → %70'lik ilan
    1. sırada, `sinif_sapma_yuzde ≈ -12.5`, `fiyat_kategorisi == "cok_uygun"`; %80'lik değişenliler ≈ 0 ("piyasa").
  - `test_agir_hasar_listeye_girmez`: çok ucuz ağır hasarlı ilan yok.
  - `test_kucuk_sinif_karsilastirilmaz`: 2 ilanlık boyalı sınıftaki ucuz ilan yok.
  - `test_az_veri_isareti`: 3 ilanlık boyalı sınıftaki ilan listede, `az_veri=True`, neden "boyalı sınıfında yalnız 3 ilan"; büyük sınıftaki ilan `az_veri=False`; tek ilanlı bir yıldaki ilan `az_veri=True`.
  - `test_yetersiz_veri_notu`: 3 ilanlık modelde `ilanlar == []` ve `not` dolu.
  - `test_api_firsatlar`: endpoint 200, yanıtta `toplam`; `ilanlar[0]` içinde `hasar_sinifi`, `sinif_sapma_yuzde`, `fiyat_kategorisi`; `adet=0` → 422.
- [ ] **Step 2:** `uv run pytest tests/test_rehber.py -q` → FAIL.
- [ ] **Step 3:** `rehber.py` ve endpoint'i yaz (yanıt modeli `FirsatIlani(IlanOzet)` + `FirsatListesi`).
- [ ] **Step 4:** PASS; tüm `uv run pytest` PASS.
- [ ] **Step 5:** Commit `feat(rehber): hasar sınıfına göre sayfalı fırsat sıralaması`.

### Task 3: İlan listesine marka/model/yıl filtresi (backend)

**Files:** Modify `backend/app/api/ilanlar.py:84` (`listele`); Test `backend/tests/test_api.py`.

**Interfaces:** Produces: `GET /api/ilanlar?marka_anahtar=&model_anahtar=&yil=` (hepsi opsiyonel, eşitlik filtresi).

- [ ] **Step 1:** `test_ilanlar_marka_model_yil_filtresi`: Clio 2014 ×2, Clio 2010 ×1, Egea ×1 → `marka_anahtar=renault&model_anahtar=clio` toplam 3; `+yil=2010` toplam 1; `marka_anahtar=fiat` toplam 1.
- [ ] **Step 2:** FAIL. **Step 3:** Üç parametreyi `where` olarak ekle. **Step 4:** PASS + tüm testler.
- [ ] **Step 5:** Commit `feat(ilanlar): marka, model ve yıl filtresi`.

### Task 4: İlan listesi ekranında marka/model/yıl filtresi (web)

**Files:**
- Modify: `web/src/features/ilanlar/filtre.ts` (`IlanFiltresi`'ne `marka_anahtar: string|null`, `model_anahtar: string|null`, `yil: number|null`; oku/yaz)
- Modify: `web/src/features/ilanlar/components/IlanlarEkrani.tsx` (filtre varsa başlığın altında `Chip`: "Renault Clio · 2010 ×", × ile üçü birden temizlenir; ad ilk ilandaki `marka`/`model`'den, yoksa anahtardan)
- Test: `web/src/features/ilanlar/filtre.test.ts` (yoksa oluştur), `web/src/features/ilanlar/IlanlarEkrani` testi varsa ona çip testi

- [ ] **Step 1:** Testler: `filtreyiOku(new URLSearchParams("marka_anahtar=renault&model_anahtar=clio&yil=2010"))` üç alanı doldurur; `yil=abc` → `null`; `filtreyiYaz` aynı sorguyu üretir; varsayılanda yazılmaz.
- [ ] **Step 2:** `cd web && npx vitest run src/features/ilanlar` → FAIL. **Step 3:** Uygula. **Step 4:** `npm test && npm run lint` PASS.
- [ ] **Step 5:** Commit `feat(web): ilan listesinde marka/model/yıl filtresi`.

### Task 5: Marka Rehberi — marka ve model listeleri, menü girişi

**Files:**
- Create: `web/src/features/rehber/{api.ts,hooks.ts,types.ts,index.ts}`, `components/MarkaListesi.tsx`, `components/ModelListesi.tsx`
- Create: `web/src/app/rehber/page.tsx`, `web/src/app/rehber/[marka]/page.tsx`
- Modify: `web/src/shared/layout/menu.ts` (Araçlar'ın başına `{ yol: "/rehber", ad: "Marka Rehberi", ikon: BookOpen }`; Piyasa girişi Task 8'e kadar kalır)
- Test: `web/src/shared/layout/AppShell.test.tsx`, `menu.test.ts` (Marka Rehberi → `/rehber` Araçlar grubunda), `web/src/features/rehber/rehber.test.tsx`

**Interfaces:**
- Consumes: `GET /api/piyasa/markalar`, `GET /api/piyasa/modeller?marka_anahtar=` (Task 1).
- Produces: `useMarkalar()`, `useMarkaModelleri(marka)`, `useModelOzeti(marka, model)`,
  `useFirsatlar(marka, model)` (`useInfiniteQuery`, `FIRSAT_SAYFA = 10`, `getNextPageParam` `features/ilanlar/hooks.ts`'teki gibi `toplam`'dan);
  tipler `MarkaSatiri`, `YilBandi`, `FirsatIlani`, `FirsatListesi`, `FiyatKategorisi`.

Görünüm: kart ızgarası; marka kartı "Renault · 3 model · 124 ilan" → `/rehber/renault`; model kartı "Clio · 80 ilan" → `/rehber/renault/clio`. Boş veri ve bilinmeyen marka için `EmptyState`.

- [ ] **Step 1:** Testler: marka listesi kartları doğru `href`'lerle; bilinmeyen markada boş durum; menüde "Marka Rehberi" `/rehber`.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula (Next 16'da `params`/`searchParams` Promise — önce docs). **Step 4:** `npm test && npm run lint` PASS.
- [ ] **Step 5:** Commit `feat(rehber): marka ve model listeleri ve menü girişi`.

### Task 6: Model özet sayfası

**Files:**
- Create: `web/src/app/rehber/[marka]/[model]/page.tsx`
- Create: `web/src/features/rehber/components/{ModelOzeti.tsx,YilFiyatGrafigi.tsx,FirsatListesi.tsx}`
- Create: `web/src/features/rehber/bant.ts` (`bant(fiyat: number, b: YilBandi): "dusuk"|"orta"|"yuksek"`)
- Reuse: `HaftalikGrafik` (`features/piyasa/components/PiyasaGrafikleri.tsx`'ten ihraç) ve `Egilim` (`PiyasaEkrani.tsx`'ten `EgilimBolumu` adıyla ihraç); Task 8'de rehbere taşınır
- Test: `web/src/features/rehber/bant.test.ts`, `web/src/features/rehber/ModelOzeti.test.tsx`

Sayfa sırası: başlık + geri bağlantısı (marka) → 4 kutucuk (eski Piyasa sayıları) → yıl çipleri ("Tüm yıllar", sonra her yıl; `?yil=` adresine yazılır) →
yıl grafiği + "En düşük / Ortanca / En yüksek" kutucukları ve bant sınırları → "Ne zaman almalı?" + haftalık grafik →
"Fırsat sıralaması" (`IlanKarti` + kategori rozeti ve "Çok uygun · değişenli benzerlerinden %12 ucuz" satırı; ilk 10, liste sonundaki
görünmez işaretçi `IntersectionObserver` ile ekrana girince `fetchNextPage()`; yedek "Daha fazla göster" düğmesi; boşsa `not`) →
"Tüm ilanları gör" düğmesi → `/ilanlar?marka_anahtar=..&model_anahtar=..[&yil=..]`.

Grafik: "Tüm yıllar"da Recharts `ComposedChart` — her yıl `[en_dusuk, en_yuksek]` aralık çubuğu + ortanca noktası.
"Az veri" uyarısı: tüm yıllar görünümünde az verili yılların çubuğu soluk ve ipucunda "az veri", grafiğin altında "Az veri: 2011 (2 ilan), 2013 (3 ilan) — aralık yanıltıcı olabilir"; seçili yıl az verili ise kutucukların üstünde uyarı kutusu. Fırsat kartında `az_veri` ise kategori rozetinin yanında "Az veri" rozeti, `title`/alt satırda neden.
Seçili yılda `ScatterChart` — x = sıra (ucuzdan pahalıya), y = fiyat, renk `bant()`'a göre (düşük `--dusus`, orta `--soluk`, yüksek `--kirmizi`), noktaya tıklayınca `/ilanlar/{id}`.

- [ ] **Step 1:** Testler: `bant` sınırlarda (`dusuk_ust` dahil düşük, `yuksek_alt` dahil yüksek, sınırlar `null` ise "orta");
  `ModelOzeti` sahte veriyle: yıl çipine tıklayınca adres `?yil=2010` olur ve kutucuklar o yılın en düşük/ortanca/en yüksek değerlerini gösterir;
  fırsat kartında hasar sınıfı ve kategori metni ("Çok uygun · değişenli benzerlerinden %12 ucuz"; pozitif sapmada "… %5 pahalı");
  `FirsatListesi` sahte 25 ilanlık sayfalı veriyle: önce 10 kart, işaretçi görününce (IntersectionObserver taklidi) 20 kart;
  son sayfadan sonra düğme ve işaretçi yok; `az_veri` fırsatta "Az veri" rozeti; az verili yıl seçilince uyarı metni; "Tüm ilanları gör" `href`'i yıl seçiliyken `yil=2010` içerir.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula (eski Piyasa dosyalarına dokunulmaz; yalnız gerekli ihraçlar). **Step 4:** `npm test && npm run lint && npm run build` PASS.
- [ ] **Step 5:** Commit `feat(rehber): model özet sayfası`.

### Task 7: Son doğrulama

- [ ] `cd backend && uv run pytest` ve `cd web && npm test && npm run lint && npm run build` — hepsi PASS (çıktılar özete yazılır).
- [ ] Yerel uygulamada elle: marka → model → özet; yıl seçimi; fırsat listesinde kaydırınca yeni ilanların yüklenmesi; fırsat kartı → ilan; "Tüm ilanları gör" filtreli liste ve çipin temizlenmesi; telefon genişliği (375 px).
- [ ] Özet + elle denenecekler listesi İsmail'e; **main'e merge/push için onay beklenir.**

### Task 8: Eski Piyasa sayfasını kaldırma (yalnız İsmail'in onayıyla)

- [ ] `HaftalikGrafik`/`EgilimBolumu`'nu `features/rehber/components/`'e taşı; `PiyasaEkrani.tsx`, `PiyasaGrafikleri.tsx` ve `PiyasaEkrani` ihracını sil (ModelSecimi, useModeller, tipler kalır — Aracımı satarsam kullanıyor).
- [ ] `web/src/app/piyasa/page.tsx`: sunucu bileşeni; `searchParams.model` "a/b" ise `redirect("/rehber/a/b")`, değilse `redirect("/rehber")`.
- [ ] `menu.ts`'ten Piyasa girişini çıkar; `AppShell.test.tsx`/`menu.test.ts` güncelle (Piyasa yok).
- [ ] `npm test && npm run lint && npm run build` PASS. Commit `refactor(piyasa): eski Piyasa sayfası Marka Rehberi'ne yönlendi`.
