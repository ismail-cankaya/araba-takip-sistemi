# Listede hasar özeti ve hasar tercihleri — uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** İlan listesinde boya/değişen/tramer özeti ve ayrıntısı; Ayarlar'da parça bazlı hasar tercihleri, uymayan ilanı gizleme ya da kırmızı işaretleme.

**Architecture:** `app/hasar.py` saf fonksiyonlarla iki sitenin hasar bölümünü ayrıştırır, açıklama analiziyle (açıklama esas) birleştirir ve tercih ihlallerini hesaplar. Birleşik sonuç `Ilan.hasar` sütununda saklanır; liste API'si bunu döndürür ve "gizle" seçiliyse ihlalli ilanları sayfalamadan önce çıkarır. Web'de ortak `HasarSatiri` bileşeni kart, tablo ve detayda kullanılır.

**Tech Stack:** FastAPI, SQLAlchemy 2, Alembic, PostgreSQL JSONB, selectolax; Next.js 16, React Query, Tailwind, Vitest; Chrome eklentisi (düz JS).

**Spec:** `docs/superpowers/specs/2026-12-10-hasar-ozeti-design.md`

## Global Constraints

- Parça anahtarları ve sırası: `on_tampon, kaput, tavan, bagaj, arka_tampon, sol_on_camurluk, sol_on_kapi, sol_arka_kapi, sol_arka_camurluk, sag_on_camurluk, sag_on_kapi, sag_arka_kapi, sag_arka_camurluk`.
- Durumlar: `orijinal | lokal | boyali | degisen`; bilinmeyen parça sözlükte yer almaz.
- Açıklama esastır: açıklamanın `null` olmayan kategori listesi o kategori için siteyi ezer; fark `cakismalar`a yazılır.
- Bilinmeyen değer hiçbir kuralı ihlal etmez; bilgisi olmayan ilan gizlenmez. Takipteki ilan gizlenmez.
- Lokal boya, `boya` kuralını ve `en_cok_boyali` sınırını ihlal etmez.
- Eklenti satıcı/iletişim bilgisi göndermez; `hasar_html` ≤ 200 000 karakter.
- Arayüz metinleri Türkçe; commit mesajlarında Claude/Co-Authored-By etiketi yok.
- Testler: `cd backend && uv run pytest`, `cd web && npm test && npm run lint && npm run build`.

## Review Focus

- arabam'da `window.damage` yok ya da JSON bozuk (site yapısı değişti) → `None` döner, tarama çökmez, açıklama analizi sürer. (Task 1 testi)
- Açıklama "boyasız" der, site 3 boyalı gösterir → boyalı sayısı 0, çelişki listelenir. (Task 2 testi)
- "Gizle" açıkken tüm ilanlar ihlalli ve sayfa boş → liste boş durumunda da "N ilan gizlendi · Göster" görünür. (Task 6 testi)
- Tercih kaydedilince liste ve ana sayfa yeniden yüklenir (eski önbellek kalmaz). (Task 7 testi: mutasyon `ilanlar` ve `panel` sorgularını geçersiz kılar)
- Açıklama yeniden analiz edilince `Ilan.hasar` güncellenir (eski birleşik sonuç kalmaz). (Task 3 testi)

---

### Task 1: Parça eşleme ve site ayrıştırıcıları

**Files:**
- Create: `backend/app/hasar.py`
- Create: `backend/tests/ornekler_tarama/arabam_hasar.html` (gerçek sayfadan kırpılmış: `backend/data/ornek_arabam.html.ilk.html` içindeki `#tab-damage-information` bölümü, ~5 KB)
- Create: `backend/tests/ornekler_tarama/sahibinden_hasar.html` (gözlenen yapıdan elle: `.classifiedInfo` içinde `<li><strong>Ağır Hasar Kayıtlı</strong><span>Hayır</span></li>`, `#classifiedProperties .damage-area .car-parts` altında 13 div — `front-right-door changed-new`, `front-hood painted-new`, `rear-left-door local-painted-new`, kalanı `original-new` — ve `.car-damage-info-list` içinde `pair-title other-pair` "Diğer Parçalar" + `selected-damage` "Tavan (Dolu Eziği)")
- Test: `backend/tests/test_hasar.py`

**Interfaces:**
- Produces: `PARCALAR: list[str]`, `PARCA_ADLARI: dict[str, str]`, `parca_anahtari(ad: str) -> str | None`, `arabam_hasar(html: str) -> dict | None`, `sahibinden_hasar(html: str) -> dict | None`, `hasar_bul(site: str, html: str) -> dict | None`. Site sonucu: `{"parcalar": {anahtar: durum}, "diger": list[str], "tramer": int | None, "agir_hasar": bool | None}`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("ad,beklenen", [
    ("Motor Kaputu", "kaput"), ("kaput", "kaput"), ("ön kaput", "kaput"),
    ("arka kaput", "bagaj"), ("bagaj kapağı", "bagaj"), ("Bagaj", "bagaj"),
    ("sağ ön çam", "sag_on_camurluk"), ("Sol Arka Çamurluk", "sol_arka_camurluk"),
    ("SAĞ ÖN KAPI", "sag_on_kapi"), ("ön tampon", "on_tampon"), ("tavan", "tavan"),
    ("sağ çamurluk", None), ("ön kapılar", None), ("lastikler", None), ("direkler", None),
])
def test_parca_anahtari(ad, beklenen): assert hasar.parca_anahtari(ad) == beklenen

def test_arabam_hasar():
    s = hasar.arabam_hasar(ORNEK("arabam_hasar.html"))
    assert s["parcalar"]["kaput"] == "degisen" and s["parcalar"]["sag_on_camurluk"] == "degisen"
    assert s["parcalar"]["bagaj"] == "boyali" and s["parcalar"]["sol_on_kapi"] == "boyali"
    assert "tavan" not in s["parcalar"]  # notset
    assert s["tramer"] is None

def test_arabam_hasar_yok_ya_da_bozuk():
    assert hasar.arabam_hasar("<html></html>") is None
    assert hasar.arabam_hasar('<div id="tab-damage-information"><script>window.damage = [bozuk</script></div>') is None

def test_sahibinden_hasar():
    s = hasar.sahibinden_hasar(ORNEK("sahibinden_hasar.html"))
    assert s["parcalar"]["sag_on_kapi"] == "degisen" and s["parcalar"]["kaput"] == "boyali"
    assert s["parcalar"]["sol_arka_kapi"] == "lokal" and s["parcalar"]["tavan"] == "orijinal"
    assert len(s["parcalar"]) == 13 and s["diger"] == ["Tavan (Dolu Eziği)"] and s["agir_hasar"] is False

def test_hasar_bul_site_secer():
    assert hasar.hasar_bul("arabam", ORNEK("sahibinden_hasar.html")) is None
```

- [ ] **Step 2: Run** `cd backend && uv run pytest tests/test_hasar.py -v` — Expected: FAIL (modül yok).
- [ ] **Step 3: Implement** in `app/hasar.py`. `parca_anahtari`: Türkçe küçük harfe çevir (`aciklama._kucuk` ile aynı), "arka kaput|bagaj" → bagaj; "kaput" → kaput; "tavan"; "tampon" + ön/arka; "çam" (çamurluk kısaltması dahil) ya da "kapı" + sağ/sol + ön/arka; eksik yön → None. arabam: `#tab-damage-information` içindeki script'ten `window.damage = (\[.*?\]);` regex + `json.loads`; `ValueText` küçük harf: `local` içerir → lokal, `paint` → boyali, `chang` → degisen, `orginal|original` → orijinal, diğerleri atlanır; parça adı `parca_anahtari(Name)`. Tramer: `.tramer-info` metninde rakam varsa `aciklama._sayi` ile tutar. sahibinden: sınıf → parça haritası (`front-bumper, front-hood, roof, rear-hood, rear-bumper, front-left-mudguard, front-left-door, rear-left-door, rear-left-mudguard, front-right-*`), durum son eki `local-painted-new` (önce kontrol), `painted-new`, `changed-new`, `original-new`; "Diğer Parçalar" başlığından sonraki `selected-damage` öğeleri `diger`; ağır hasar `.classifiedInfo li` metninde "Ağır Hasar Kayıtlı" + Evet/Hayır. Bölüm yoksa ya da hiç parça çıkmazsa `None` (bozuk JSON'da `log.warning`).
- [ ] **Step 4: Run** the tests — Expected: PASS.
- [ ] **Step 5: Commit** `feat(hasar): site hasar bölümü ayrıştırıcıları ve parça eşleme`

### Task 2: Birleştirme ve ihlaller

**Files:**
- Modify: `backend/app/hasar.py`
- Test: `backend/tests/test_hasar.py`

**Interfaces:**
- Consumes: Task 1 site sonucu; açıklama alanları (`IlanDetayi.alanlar`: `boyali_parcalar`, `lokal_boyali_parcalar`, `degisen_parcalar` listeleri ya da `None`, `tramer_tutari`, `agir_hasar`).
- Produces: `birlestir(site: dict | None, aciklama: dict | None) -> dict | None` → `{"parcalar", "diger", "tramer", "agir_hasar", "cakismalar": list[str], "kaynaklar": list[str]}`; `VARSAYILAN_TERCIH: dict`; `ihlaller(h: dict | None, t: dict) -> list[str]`.

- [ ] **Step 1: Write the failing tests**

```python
def test_aciklama_kazanir_ve_celiski_yazilir():
    site = {"parcalar": {"kaput": "degisen", "tavan": "boyali"}, "diger": [], "tramer": None, "agir_hasar": None}
    a = {"degisen_parcalar": [], "boyali_parcalar": None, "lokal_boyali_parcalar": None, "tramer_tutari": 8000}
    h = hasar.birlestir(site, a)
    assert "kaput" not in h["parcalar"] and h["parcalar"]["tavan"] == "boyali" and h["tramer"] == 8000
    assert h["cakismalar"] == ["Sitede değişen: Kaput; açıklamada geçmiyor"]
    assert h["kaynaklar"] == ["site", "aciklama"]

def test_aciklama_parcayi_ezer_eslenemeyen_digere():
    site = {"parcalar": {"kaput": "boyali"}, "diger": [], "tramer": None, "agir_hasar": None}
    h = hasar.birlestir(site, {"degisen_parcalar": ["motor kaputu", "direkler"]})
    assert h["parcalar"]["kaput"] == "degisen" and h["diger"] == ["direkler (değişen)"]
    assert h["cakismalar"] == ["Kaput: sitede boyalı, açıklamada değişen"]

def test_boyasiz_aciklama_siteyi_ezer():
    site = {"parcalar": {"kaput": "boyali", "tavan": "lokal", "bagaj": "boyali"}, "diger": [], "tramer": None, "agir_hasar": None}
    h = hasar.birlestir(site, {"boyali_parcalar": [], "lokal_boyali_parcalar": [], "degisen_parcalar": None})
    assert h["parcalar"] == {} and len(h["cakismalar"]) == 3

def test_hatasiz_aciklama_tum_site_parcalarini_orijinal_yapar():
    site = {"parcalar": {"kaput": "orijinal", "tavan": "boyali"}, "diger": [], "tramer": None, "agir_hasar": None}
    h = hasar.birlestir(site, {"boyali_parcalar": [], "lokal_boyali_parcalar": [], "degisen_parcalar": []})
    assert h["parcalar"] == {"kaput": "orijinal", "tavan": "orijinal"}

def test_ikisi_de_yoksa_none(): assert hasar.birlestir(None, None) is None

def test_ihlaller():
    h = {"parcalar": {"kaput": "degisen", "tavan": "boyali", "bagaj": "lokal"}, "tramer": 30000, "agir_hasar": True}
    t = {**hasar.VARSAYILAN_TERCIH, "parcalar": {"kaput": "degisen", "tavan": "boya", "bagaj": "boya"},
         "en_cok_boyali": 0, "tramer_ust": 20000, "agir_hasar": True}
    assert hasar.ihlaller(h, t) == ["kaput", "tavan", "boyali_sayisi", "tramer", "agir_hasar"]
    assert hasar.ihlaller(None, t) == []
    assert hasar.ihlaller({"parcalar": {}, "tramer": None, "agir_hasar": None}, t) == []
```

- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement** `birlestir` per spec steps 1-4 (kategori ↔ durum: `boyali_parcalar`→boyali, `lokal_boyali_parcalar`→lokal, `degisen_parcalar`→degisen; Türkçe durum adları "boyalı", "lokal boyalı", "değişen", "orijinal"; "hatasız" = üç liste de `[]`). `VARSAYILAN_TERCIH = {"parcalar": {}, "en_cok_degisen": None, "en_cok_boyali": None, "tramer_ust": None, "agir_hasar": False, "eylem": "isaretle"}`. `ihlaller` sırası: parçalar `PARCALAR` sırasıyla, sonra `degisen_sayisi`, `boyali_sayisi`, `tramer` (`tramer > tramer_ust`), `agir_hasar`.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(hasar): açıklama esaslı birleştirme ve tercih ihlalleri`

### Task 3: Saklama, göç ve otomatik yeniden hesaplama

**Files:**
- Create: `backend/alembic/versions/0010_hasar.py`
- Modify: `backend/app/models.py` (`Ilan.site_hasar`, `Ilan.hasar` JSONB null; `HasarTercihi` tablo `hasar_tercihi`: `id`, `degerler` JSONB, `zaman`)
- Modify: `backend/app/hasar.py`, `backend/app/aciklama.py` (`analiz_et` sonunda `hasar.guncelle`)
- Test: `backend/tests/test_hasar.py`

**Interfaces:**
- Produces: `guncelle(session, ilan: Ilan) -> None` (ilanın `IlanDetayi.alanlar` + `site_hasar` → `ilan.hasar`), `site_kaydet(session, ilan: Ilan, site: dict, simdi: datetime) -> None` (`site_hasar = {**site, "zaman": iso}` ve `guncelle`), `tercih_getir(session) -> dict`, `tercih_kaydet(session, t: dict) -> dict`.

- [ ] **Step 1: Write the failing tests**: `test_site_kaydet_hasari_hesaplar` (ilan_ekle → site_kaydet → `ilan.hasar["parcalar"]["kaput"] == "degisen"`, `kaynaklar == ["site"]`); `test_aciklama_analizi_hasari_gunceller` (site kaydı sonra `aciklama.analiz_et` monkeypatch'li `ollama_cikar` ile "değişensiz" metin → `"kaput" not in ilan.hasar["parcalar"]`); `test_tercih_varsayilan_ve_kayit` (`tercih_getir` = `VARSAYILAN_TERCIH`; kaydet sonrası geri okunur).
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement**: göç 0010 (`revision="0010"`, `down_revision="0009"`) iki sütun + tablo, sonra mevcut `ilan_detaylari` satırları için `hasar.birlestir(None, alanlar)` ile `ilanlar.hasar` doldurur (ham SQL okuma + `sa.text` UPDATE, JSON `json.dumps`). `guncelle` ve `site_kaydet` `hasar.py`'de; `analiz_et` en sonda `hasar.guncelle(session, session.get(Ilan, ilan_id))` çağırır (döngüsel içe aktarma olmaması için `hasar.py` modelleri içe aktarır, `aciklama.py` `hasar`ı içe aktarır).
- [ ] **Step 4: Run** `uv run pytest tests/test_hasar.py tests/test_aciklama.py -v` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(hasar): birleşik hasarı sakla, göç ve tercih tablosu`

### Task 4: Veriyi alma — tarama ve eklenti

**Files:**
- Modify: `backend/app/tarama/isci.py:_detaylar` (detay HTML'inden `hasar.hasar_bul(site, sayfa.html)`; sonuç varsa `hasar.site_kaydet`)
- Modify: `backend/app/api/aciklamalar.py` (`metin: str | None = Field(None, min_length=20, max_length=20000)`, `hasar_html: str | None = Field(None, max_length=200000)`; ikisi de yoksa 422; hasar varsa `site_kaydet`; metin yoksa yanıt `durum="hasar"`, `alanlar={}` ile `AciklamaCikti` — `kaynak="site"`)
- Modify: `extension/okuyucular.js` (`aciklamaOku` dönüşüne `hasar_html`: arabam `#tab-damage-information`, sahibinden `.damage-area` outerHTML + `.classifiedInfo li` içinden yalnızca "Ağır Hasar" satırının outerHTML'i; ikisi de yoksa alan yok; açıklama yok ama hasar varsa hata değil), `extension/popup.js` (gövdeye `hasar_html`), `extension/okuyucular.test.js`
- Test: `backend/tests/test_tarama_isci.py`, `backend/tests/test_api.py`

**Interfaces:**
- Consumes: Task 1 `hasar_bul`, Task 3 `site_kaydet`.

- [ ] **Step 1: Write the failing tests**: isçi testi — mevcut sahte tarayıcı detay HTML'i olarak `ornekler_tarama/arabam_hasar.html` içeriğini döndürünce ilanın `site_hasar` ve `hasar` dolu; açıklama okunamasa da (`aciklama_okunamayan` artar) hasar saklanır. API testi — `POST /api/aciklamalar` yalnızca `hasar_html` ile 200 ve ilan `hasar` dolu; ne metin ne hasar → 422. Eklenti testi — arabam/sahibinden örnek DOM'unda `aciklamaOku().hasar_html` dolu, satıcı adı içermez.
- [ ] **Step 2: Run** `uv run pytest tests/test_tarama_isci.py tests/test_api.py -k hasar -v` ve `cd extension && node --test` (mevcut çalıştırma biçimi) — Expected: FAIL.
- [ ] **Step 3: Implement** as listed.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(hasar): taramada ve eklentide site hasar bölümünü oku`

### Task 5: Liste API'si, gizleme ve tercih uçları

**Files:**
- Create: `backend/app/api/hasar.py` (`GET/PUT /api/hasar-tercihi`; pydantic: `parcalar: dict[Literal[*PARCALAR], Literal["farketmez","degisen","boya"]]`, sayılar `ge=0` ya da None, `tramer_ust ge=0`, `agir_hasar: bool`, `eylem: Literal["isaretle","gizle"]`), `backend/app/main.py` (router)
- Modify: `backend/app/semalar.py` (`IlanOzet.hasar: dict | None = None`, `IlanOzet.hasar_ihlal: list[str] = []`, `IlanListesi.hasar_gizlenen: int = 0`), `backend/app/api/ilanlar.py` (`_ozet_alanlari` hasar + `ozetle` ihlal; `listele(hasar_gizle: bool = True)`), `backend/app/api/panel.py`
- Test: `backend/tests/test_api.py`, `backend/tests/test_panel.py`

**Interfaces:**
- Consumes: Task 2 `ihlaller`, Task 3 `tercih_getir`/`tercih_kaydet`.
- Produces: `hasar.gizli_idler(session, tercih: dict) -> set[int]` (eylem `gizle` değilse boş; `hasar` dolu ve `takip` false ilanlardan ihlali olanlar). JSON: `ogeler[].hasar`, `ogeler[].hasar_ihlal`, `hasar_gizlenen`.

- [ ] **Step 1: Write the failing tests**: `test_liste_hasar_ve_ihlal` (kaput değişen ilan + tercih `kaput: degisen`, eylem isaretle → `hasar_ihlal == ["kaput"]`, ilan listede); `test_liste_gizler_ve_sayar` (eylem gizle → ilan yok, `hasar_gizlenen == 1`, `toplam` gizlenmeyenleri sayar; `hasar_gizle=false` → ilan var); `test_takipteki_gizlenmez`; `test_bilgisi_olmayan_gizlenmez`; `test_tercih_put_dogrular` (bilinmeyen parça → 422); panelde gizli ilan `yeniler`de yok.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement**: `listele` başında `gizli = hasar.gizli_idler(...)` (yalnız `hasar_gizle` true iken), sorguya `Ilan.id.notin_(gizli)`; `hasar_gizlenen` = bu sorgunun diğer filtreleriyle birlikte gizlenen sayı (filtrelerle sorgu - gizlemesiz sayım farkı). Panel listelerinde aynı `notin_`.
- [ ] **Step 4: Run** `uv run pytest -v` (tümü) — Expected: PASS.
- [ ] **Step 5: Commit** `feat(hasar): liste çıktısında hasar, tercih uçları ve gizleme`

### Task 6: Web — hasar satırı, ayrıntı, liste entegrasyonu

**Files:**
- Create: `web/src/shared/lib/hasar.ts` (tipler `HasarOzeti`, `PARCA_ADLARI`, `hasarOzetMetni(h, ihlal) -> { parcalar: {metin, kirmizi}[] , ton: "yok"|"temiz"|"var" }`), `web/src/shared/ui/HasarSatiri.tsx`, `web/src/shared/lib/hasar.test.ts`, `web/src/shared/ui/HasarSatiri.test.tsx`
- Modify: `web/src/shared/ui/index.ts`, `web/src/features/ilanlar/types.ts` (`hasar`, `hasar_ihlal`, `IlanListesi.hasar_gizlenen`), `IlanKarti.tsx`, `IlanTablosu.tsx` ("Hasar" sütunu), `IlanlarEkrani.tsx` (gizlenen bildirimi + "Göster" → filtrede `hasar_gizle: false`), `filtre.ts` (`hasar_gizle` alanı, varsayılan true, URL'de yalnız false yazılır)

**Interfaces:**
- Consumes: Task 5 JSON.
- Produces: `<HasarSatiri hasar={HasarOzeti | null} ihlal={string[]} />`.

- [ ] **Step 1: Write the failing tests**: `hasarOzetMetni(null)` → ton "yok", metin "Hasar bilgisi yok"; temiz (`parcalar` hepsi orijinal, tramer 0/null) → "Boyasız, değişensiz"; `{kaput: degisen, sag_on_kapi: degisen, tavan: boyali, bagaj: lokal}` + tramer 8000 + ihlal `["kaput"]` → ilk parça "Kaput değişen" kırmızı, ardından "2 değişen · 1 boyalı · 1 lokal · 8 bin TL tramer"; ağır hasar → "Ağır hasar" kırmızı. Bileşen: ayrıntı düğmesine tıklayınca kategori listeleri, çelişkiler ve kaynak görünür; fare üstüne gelince de açılır. `IlanlarEkrani`: `hasar_gizlenen: 3` ve boş `ogeler` → "3 ilan hasar tercihiniz nedeniyle gizlendi" ve "Göster" düğmesi görünür.
- [ ] **Step 2: Run** `cd web && npx vitest run src/shared` — Expected: FAIL.
- [ ] **Step 3: Implement**: kırmızı için mevcut renk belirteçleri arasında yoksa `globals.css`'e `--color-kirmizi` ekle. Ayrıntı kutusu: `relative z-10` sarmalayıcı, `onMouseEnter/Leave` + `onFocus/Blur` + tıklama ile aç/kapa, `role="tooltip"` değil `aria-expanded` düğme + bölge; kartın tam-kart bağlantısının üstünde kalır.
- [ ] **Step 4: Run** `npm test` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(web): ilan listesinde hasar özeti ve ayrıntısı`

### Task 7: Web — detay bölümü ve Ayarlar'da hasar tercihleri

**Files:**
- Create: `web/src/features/ayarlar/components/HasarTercihleri.tsx`, `web/src/features/ayarlar/HasarTercihleri.test.tsx`, `web/src/features/ilan-detay/components/HasarBolumu.tsx`
- Modify: `web/src/features/ayarlar/api.ts`, `hooks.ts` (`useHasarTercihi`, `useHasarTercihiKaydet` — başarıda `["ilanlar"]` ve `["panel"]` sorgu anahtarlarını geçersiz kılar; gerçek anahtarları `features/ilanlar/hooks.ts` ve `features/panel/hooks.ts`'den al), `AyarlarEkrani.tsx`, `features/ilan-detay/types.ts`, `IlanDetayEkrani.tsx` (HasarBolumu, AciklamaBulgulari'nın üstünde)

**Interfaces:**
- Consumes: Task 5 uçları, Task 6 `PARCA_ADLARI`/`HasarOzeti`.

- [ ] **Step 1: Write the failing tests**: form 13 parçayı "Fark etmez / Değişen olmasın / Boya da olmasın" seçimiyle gösterir; "Kaput" için "Değişen olmasın" + eylem "Listeden gizle" seçip Kaydet → PUT gövdesi `{parcalar: {kaput: "degisen", ...}, eylem: "gizle", ...}`; başarıdan sonra ilan ve panel sorguları geçersiz kılınır. Detay: 13 parça durum rozetiyle, bilinmeyenler "belirtilmemiş", çelişkiler listelenir.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement**.
- [ ] **Step 4: Run** `npm test && npm run lint && npm run build` — Expected: PASS.
- [ ] **Step 5: Commit** `feat(web): hasar tercihleri ayarı ve detayda boya/değişen bölümü`

### Task 8: Doğrulama, belge, birleştirme

- [ ] **Step 1:** `cd backend && uv run pytest` ve `cd web && npm test && npm run lint && npm run build` — hepsi geçer.
- [ ] **Step 2:** `docker compose up -d --build`; göç 0010 çalışır; `/ilanlar` sayfasında açıklaması okunmuş ilanlarda hasar satırı görünür; Ayarlar'da "Kaput: Değişen olmasın" + gizle → liste azalır ve bildirim çıkar; işaretle → kırmızı. Bir arabam ilanını eklentiyle ya da detaylı taramayla okut, `site_hasar` dolar.
- [ ] **Step 3:** README'ye kısa "Hasar özeti ve tercihleri" bölümü; commit `docs: hasar özeti`.
- [ ] **Step 4:** `main`'e birleştir ve gönder (faz sonu kuralı).
