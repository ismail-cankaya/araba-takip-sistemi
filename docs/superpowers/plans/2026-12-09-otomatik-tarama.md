# Otomatik Tarama Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** arabam.com ve sahibinden.com'u kullanıcının programına göre, ekranda görünmeyen bir Docker tarayıcısıyla hızlı/detaylı modda taramak; detaylı modda ilan açıklamalarını analiz etmek.

**Architecture:** API (FastAPI + APScheduler) program saatlerinde `tarama_isleri` tablosuna iş ekler. Yeni `tarayici` konteyneri (Xvfb + Debian Chromium + Playwright, noVNC canlı görünüm) işleri sırayla alır, sayfaları eklentinin okuyucu JS'iyle okur ve mevcut `kayit.yakalama_isle` / `aciklama.analiz_et` hattına verir. İş akışı mantığı ince bir `Tarayici` protokolünün arkasında, sahte tarayıcıyla test edilir.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, APScheduler 3, selectolax, Playwright (Python, sistem Chromium'u), Xvfb, x11vnc, noVNC; Next.js 16 / React 19.

**Spec:** [docs/superpowers/specs/2026-12-09-otomatik-tarama-design.md](../specs/2026-12-09-otomatik-tarama-design.md)

## Global Constraints

- Gizleme yok: stealth eklentisi, sahte parmak izi, `navigator.webdriver` değiştirme, CAPTCHA çözücü, proxy yok. Doğrulama düğmesine basılmaz.
- Varsayılanlar (spec'ten): sayfa arası 20–40 sn, detay arası 15–30 sn, `azami_sayfa` 3, `azami_detay` 50, aynı arama+site en az 3 saat, site başına günde 40 sayfa / 200 detay, sessiz saat 00:00–07:00, kullanıcı bekleme 30 dk, otomatik giriş 6 saatte en çok 1 deneme, kaçan tarama penceresi 12 saat, açıklama okunamayan oranı > %30 → `yapı değişti` uyarısı.
- Detay seçimi varsayılanı: `["yeni", "fiyat_degisen", "analizsiz"]`.
- Açıklama metni saklanmaz (yalnız `analiz_et`'in özeti). Satıcı adı/telefon/başlık saklanmaz.
- `SAHIBINDEN_EPOSTA` / `SAHIBINDEN_SIFRE` yalnız `tarayici` konteynerinde; log'a, veritabanına, hata kaydına yazılmaz; giriş sayfası HTML'i hata kaydı olarak saklanmaz.
- Yeni temel imaj çekilmez: `tarayici` imajı `python:3.12-slim` üzerine apt ile kurulur (yerelde var).
- Kullanıcıya görünen metinler Türkçe. Commit'lere Claude etiketi (Co-Authored-By, Claude-Session) eklenmez.
- Saat dilimi `Europe/Istanbul` (`ayarlar.saat_dilimi`); veritabanında UTC.
- Testler: `cd backend && uv run pytest` (PostgreSQL 127.0.0.1:5433 açık olmalı). Web: `cd web && npm run lint && npm run build`.

## Review Focus

1. Doğrulama/giriş ekranında kalan sayfa "0 ilan, başarılı" sayılmamalı → Task 6 `sayfa_turu` testleri + Task 8 `test_dogrulama_ekraninda_kullanici_beklenir`.
2. İşçi çöker/yeniden başlarsa `calisiyor` kalan iş sonsuza kadar sırayı tıkamamalı → Task 4 `test_yarim_kalan_isler_hataya_doner`.
3. Program ve elle tarama aynı arama+site için çift iş üretmemeli → Task 4 `test_ayni_arama_site_icin_cift_is_eklenmez`.
4. Şifre ve giriş sayfası hata kaydına/log'a sızmamalı → Task 8 `test_giris_sayfasi_hata_kaydina_yazilmaz`.
5. Ollama kapalıyken detaylı tarama durmamalı; analiz `hata` olarak sayılıp devam etmeli → Task 8 `test_ollama_hatasinda_tarama_devam_eder`.

---

## Dosya yapısı

```
backend/app/tarama/__init__.py
backend/app/tarama/ayarlar.py       # program/ayar şemaları, genel ayarların okunup yazılması
backend/app/tarama/program.py       # saf zaman hesapları: son planlanan an, sessiz saat, kaçanlar
backend/app/tarama/sira.py          # iş ekleme, alma, bitirme, günlük kullanım
backend/app/tarama/sayfalar.py      # sayfa türü tanıma, sonraki sayfa adresi, açıklama bulma
backend/app/tarama/secim.py         # detaylı modda girilecek ilanların seçimi
backend/app/tarama/isci.py          # iş akışı (Tarayici protokolü üzerinden)
backend/app/tarama/playwright_tarayici.py  # gerçek tarayıcı katmanı
backend/app/tarama/__main__.py      # işçi döngüsü (python -m app.tarama)
backend/app/api/taramalar.py        # elle tarama, liste, iptal, devam, giriş, ayarlar
backend/Dockerfile.tarayici, backend/tarayici-baslat.sh
backend/alembic/versions/0009_tarama.py
web/app/taramalar/page.tsx, web/app/ayarlar/page.tsx, web/components/ProgramDuzenleyici.tsx
```

Değişen: `app/models.py`, `app/semalar.py`, `app/kayit.py`, `app/api/yakalamalar.py`, `app/api/aramalar.py`, `app/zamanlayici.py`, `app/main.py`, `app/bildirim.py`, `docker-compose.yml`, `.env.example`, `README.md`, `web/lib/api.ts`, `web/components/AramaFormu.tsx`, `web/app/layout.tsx`.

Önce: `git checkout -b otomatik-tarama`.

---

### Task 1: Veri modeli, şemalar ve göç

**Files:**
- Create: `backend/app/tarama/__init__.py` (boş), `backend/app/tarama/ayarlar.py`, `backend/alembic/versions/0009_tarama.py`
- Modify: `backend/app/models.py`, `backend/app/semalar.py`
- Test: `backend/tests/test_tarama_ayarlar.py`

**Interfaces:**
- Produces:
  - `models.TaramaIsi` (`tarama_isleri`): `id`, `arama_id: int | None` (FK aramalar, CASCADE; `giris` işinde None), `site: str(20)`, `mod: str(10)` (`hizli|detayli|giris`), `tetikleyen: str(10)` (`program|elle|kacan`), `durum: str(25)` (`bekliyor|calisiyor|kullanici_bekleniyor|bitti|hata|atlandi|iptal`), `sebep: Text|None`, `ilerleme: str(200)|None`, `devam_istendi: bool=False`, `iptal_istendi: bool=False`, `planlanan: DateTime(tz)`, `baslangic`, `bitis: DateTime(tz)|None`, sayaçlar `sayfa_sayisi, ilan_okunan, yeni, fiyat_degisen, detay_acilan, analiz_edilen, aciklama_okunamayan: int=0`. Index `(site, durum)`.
  - `models.Arama` ek kolonlar: `otomatik: bool=False`, `program: JSONB=[]`, `tarama_ayarlari: JSONB={}`.
  - `tarama/ayarlar.py`:
    - `ProgramSatiri(BaseModel)`: `gunler: list[int]` (0=Pzt…6=Paz, en az 1, tekrarsız, sıralı), `saat: str` (`SS:DD`, `semalar._SAAT` ile), `mod: Literal["hizli","detayli"]`, `siteler: list[Literal["arabam","sahibinden"]]` (en az 1).
    - `AramaTaramaAyarlari(BaseModel)`: `azami_sayfa: int = 3` (1–20), `azami_detay: int = 50` (0–200), `detay_secimi: list[Literal["yeni","fiyat_degisen","analizsiz","hepsi"]] = ["yeni","fiyat_degisen","analizsiz"]`, `erken_dur: bool = True`.
    - `GenelTaramaAyarlari(BaseModel)`: `siteler: dict[str,bool] = {"arabam": True, "sahibinden": True}`, `sayfa_bekleme: tuple[int,int] = (20,40)`, `detay_bekleme: tuple[int,int] = (15,30)`, `en_az_aralik_saat: float = 3`, `gunluk_sayfa: int = 40`, `gunluk_detay: int = 200`, `sessiz_baslangic: str = "00:00"`, `sessiz_bitis: str = "07:00"`, `kullanici_bekleme_dk: int = 30`. Bekleme çiftlerinde min ≤ maks doğrulanır.
    - `genel_oku(session) -> GenelTaramaAyarlari` / `genel_yaz(session, a: GenelTaramaAyarlari) -> None`: `SistemAnahtari(ad="tarama_ayarlari")` JSON.
    - `oturum_oku(session, site) -> dict` / `oturum_yaz(session, site, **alanlar) -> None`: `SistemAnahtari(ad=f"oturum_{site}")` JSON; alanlar `son_giris`, `son_deneme`, `basarisiz: bool`, `giris_istendi` (ISO zaman metinleri).
  - `semalar.AramaGirdi` ek alanlar: `otomatik: bool = False`, `program: list[ProgramSatiri] = []`, `tarama_ayarlari: AramaTaramaAyarlari = AramaTaramaAyarlari()` (`AramaCikti` miras alır).

- [ ] **Step 1: Failing tests** — `test_tarama_ayarlar.py`:
  - `test_program_satiri_gecersiz_saat`: `ProgramSatiri(gunler=[0], saat="25:00", mod="hizli", siteler=["arabam"])` → `ValidationError`.
  - `test_program_satiri_bos_site_ve_gun`: `siteler=[]` ve ayrıca `gunler=[]` → `ValidationError`; `gunler=[7]` → `ValidationError`.
  - `test_program_satiri_gunler_siralanir`: `gunler=[4,0,4]` → `[0,4]`.
  - `test_arama_ayarlari_varsayilan`: `AramaTaramaAyarlari()` == `azami_sayfa=3, azami_detay=50, detay_secimi=["yeni","fiyat_degisen","analizsiz"], erken_dur=True`.
  - `test_genel_bekleme_min_maks`: `GenelTaramaAyarlari(sayfa_bekleme=(40,20))` → `ValidationError`.
  - `test_genel_ayarlar_kaydedilir(session)`: `genel_oku` boş veritabanında varsayılanı döndürür; `gunluk_sayfa=10` yazılıp okununca 10.
  - `test_oturum_yaz_birlestirir(session)`: `oturum_yaz(s,"sahibinden",son_deneme="x")`, sonra `oturum_yaz(s,"sahibinden",basarisiz=True)` → `oturum_oku` her iki alanı içerir.
- [ ] **Step 2:** `uv run pytest tests/test_tarama_ayarlar.py -v` → FAIL (modül yok).
- [ ] **Step 3:** Modelleri, şemaları ve `0009_tarama.py` göçünü yaz (`down_revision="0008"`; `aramalar` kolonları `server_default` ile: `false`, `'[]'::jsonb`, `'{}'::jsonb`).
- [ ] **Step 4:** Testler PASS; `uv run pytest` tamamı PASS (mevcut arama API testleri yeni alanların varsayılanlarıyla geçmeli).
- [ ] **Step 5:** Commit `feat(tarama): iş tablosu, program ve ayar şemaları`.

---

### Task 2: Kayıt sonrası işlemleri ortaklaştır

API route'undaki değerleme + bildirim metni hesabı işçide de gerekiyor.

**Files:**
- Modify: `backend/app/kayit.py`, `backend/app/api/yakalamalar.py`
- Test: `backend/tests/test_kayit.py`

**Interfaces:**
- Produces:
  - `kayit.kayit_sonrasi(session: Session, arama: Arama, sonuc: YakalamaSonucu) -> str | None`: route'taki blok aynen (değerleme `begin_nested` içinde, `tercih` uymayanlar, `bildirim.kayit_ozeti_metni`); `sonuc.yakalama.durum != "tamam"` ise None.
  - `kayit.sonuclari_birlestir(sonuclar: list[YakalamaSonucu]) -> YakalamaSonucu`: `yeni_ilanlar`, `dusenler`, `tekrar` birleştirilir; `ilk_kayit` = herhangi biri; `yakalama` oturuma **eklenmeyen** yeni bir `Yakalama` nesnesi (`arama_id`, `kaynak`, `zaman` ilk sonuçtan; `okunan`, `yeni`, `fiyat_degisen` toplam; `durum="tamam"` en az biri tamamsa, değilse `"hata"`).
- [ ] **Step 1: Failing tests** (test_kayit.py'ye):
  - `test_sonuclari_birlestir_toplar(session)`: aynı aramaya iki sayfa `yakalama_isle` (ortak `simdi`), birleşimde `okunan` = iki sayfanın toplamı, `yeni_ilanlar` uzunluğu toplam, birleşik `yakalama` `session.new` içinde değil.
  - `test_kayit_sonrasi_hata_durumunda_none(session)`: hatalı (yapı değişti) yakalamada `kayit_sonrasi` → `None`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Fonksiyonları yaz; `api/yakalamalar.kaydet` `kayit_sonrasi` kullanır (davranış aynı).
- [ ] **Step 4:** `uv run pytest tests/test_kayit.py tests/test_api.py -v` PASS.
- [ ] **Step 5:** Commit `refactor: kayıt sonrası değerleme ve özet ortak fonksiyonda`.

---

### Task 3: Program zaman hesapları (saf)

**Files:**
- Create: `backend/app/tarama/program.py`
- Test: `backend/tests/test_tarama_program.py`

**Interfaces:**
- Consumes: `ProgramSatiri`, `GenelTaramaAyarlari`.
- Produces:
  - `son_planlanan(satir: ProgramSatiri, simdi: datetime, tz: str, pencere: timedelta = timedelta(hours=12)) -> datetime | None`: `simdi`'den önceki ya da eşit, pencere içindeki en son program anı (UTC, tz-aware).
  - `sessiz_mi(an: datetime, genel: GenelTaramaAyarlari, tz: str) -> bool`: yerel saat `[baslangic, bitis)` içinde mi; başlangıç > bitiş ise gece yarısını aşan aralık; başlangıç == bitiş → hiçbir zaman sessiz değil.
  - `KACAN_PENCERE = timedelta(hours=12)`.
- [ ] **Step 1: Failing tests** (tz `Europe/Istanbul`, UTC+3):
  - `test_son_planlanan_ayni_gun`: satır Pzt 09:00; `simdi` = Pzt 2026-12-07 10:30 yerel → Pzt 09:00 yerel (06:00 UTC).
  - `test_son_planlanan_pencere_disi`: aynı satır, `simdi` = Pzt 23:00 yerel → `None` (14 saat önce).
  - `test_son_planlanan_onceki_gun`: satır Pzt+Sal 22:00; `simdi` = Sal 2026-12-08 07:00 yerel → Pzt 22:00 yerel.
  - `test_son_planlanan_tam_saatinde`: `simdi` = satır anı → o an.
  - `test_sessiz_varsayilan`: 03:00 yerel → True, 07:00 → False, 23:59 → False.
  - `test_sessiz_gece_yarisini_asan`: başlangıç "23:00", bitiş "06:00": 23:30 True, 05:59 True, 12:00 False.
  - `test_sessiz_esit_kapali`: başlangıç == bitiş → her zaman False.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula (`zoneinfo`). **Step 4:** PASS.
- [ ] **Step 5:** Commit `feat(tarama): program zaman hesapları`.

---

### Task 4: İş sırası

**Files:**
- Create: `backend/app/tarama/sira.py`
- Test: `backend/tests/test_tarama_sira.py`

**Interfaces:**
- Consumes: `TaramaIsi`, `Arama`, `program.son_planlanan`, `program.sessiz_mi`, `ayarlar.genel_oku`.
- Produces:
  - `AKTIF = ("bekliyor", "calisiyor", "kullanici_bekleniyor")`
  - `class EklenemezHatasi(Exception)` (mesaj Türkçe, kullanıcıya gösterilir) ve alt türü `class AralikHatasi(EklenemezHatasi)`.
  - `is_ekle(session, arama: Arama | None, site: str, mod: str, tetikleyen: str, simdi: datetime, zorla: bool = False) -> TaramaIsi`: kurallar sırasıyla: site genel ayarda kapalıysa `EklenemezHatasi`; aynı `arama_id`+`site` için `AKTIF` durumda iş varsa `EklenemezHatasi("Bu arama için ... zaten sırada")`; `tetikleyen != "elle"` ve `sessiz_mi(simdi)` → `EklenemezHatasi`; son `bitti` işin `bitis`'i `en_az_aralik_saat` içindeyse ve `zorla` değilse `AralikHatasi`. `giris` modu (arama None) yalnız aktif giriş işi kontrolüne tabi.
  - `siradakini_al(session, simdi) -> TaramaIsi | None`: `durum="bekliyor"` en eski `planlanan`, `with_for_update(skip_locked=True)`; `durum="calisiyor"`, `baslangic=simdi`.
  - `bitir(session, is_: TaramaIsi, durum: str, simdi: datetime, sebep: str | None = None) -> None`.
  - `yarim_kalanlari_kapat(session, simdi) -> int`: `calisiyor`/`kullanici_bekleniyor` → `hata`, `sebep="İşçi yeniden başladı"`.
  - `bugun_kullanilan(session, site, simdi, tz) -> tuple[int, int]`: yerel günün başından beri o sitedeki işlerin `sayfa_sayisi` ve `detay_acilan` toplamı.
  - `kacanlari_ekle(session, aramalar: list[Arama], simdi: datetime) -> list[TaramaIsi]`: her `aktif and otomatik` arama, her program satırı, her site için `son_planlanan` varsa ve o andan sonra `planlanan`'ı olan (herhangi durumda) iş yoksa `is_ekle(..., tetikleyen="kacan")`; `EklenemezHatasi` yutulur. Aynı arama+site için birden çok satır kaçmışsa tek iş, mod `detayli` öncelikli.
- [ ] **Step 1: Failing tests:**
  - `test_ayni_arama_site_icin_cift_is_eklenmez`: `bekliyor` iş varken ikinci `is_ekle` → `EklenemezHatasi`; farklı site → eklenir.
  - `test_kapali_site_eklenmez`: genel ayarda `sahibinden: False` → `EklenemezHatasi`.
  - `test_sessiz_saatte_program_eklenmez_elle_eklenir`: 03:00 yerel, `tetikleyen="program"` → hata; `"elle"` → eklenir.
  - `test_en_az_aralik`: 1 saat önce `bitti` iş → `AralikHatasi`; `zorla=True` → eklenir; 4 saat önce → eklenir.
  - `test_siradakini_al_en_eskiyi_alir`: iki iş, `planlanan` sırası; durum `calisiyor`, ikinci çağrı ikinciyi alır, üçüncü None.
  - `test_yarim_kalan_isler_hataya_doner`: `calisiyor` ve `kullanici_bekleniyor` iki iş → 2 döner, ikisi `hata`, sebep "İşçi yeniden başladı".
  - `test_bugun_kullanilan_dunu_saymaz`: dün 10 sayfa, bugün 3 sayfa+5 detay → `(3, 5)`.
  - `test_kacanlari_ekle_bir_kez`: satır 09:00 her gün, şimdi 10:00, iş yok → 1 iş `tetikleyen="kacan"`; tekrar çağrı → 0 (aktif iş var); 09:05'te `planlanan`'lı `bitti` iş varsa → 0.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula. **Step 4:** PASS.
- [ ] **Step 5:** Commit `feat(tarama): iş sırası, kaçan taramalar, günlük kullanım`.

---

### Task 5: Zamanlayıcı ve API

**Files:**
- Create: `backend/app/api/taramalar.py`
- Modify: `backend/app/zamanlayici.py`, `backend/app/main.py`, `backend/app/api/aramalar.py`, `backend/app/semalar.py`
- Test: `backend/tests/test_tarama_api.py`

**Interfaces:**
- Consumes: Task 1, 3, 4.
- Produces:
  - `zamanlayici.TARAMA_ONEK = "tarama-"`; `tarama_islerini_yenile(scheduler, aramalar) -> list[str]`: önce `tarama-` işlerini siler; her `aktif and otomatik` arama, her program satırı için `CronTrigger(day_of_week="mon,tue,...", hour, minute, timezone)` (0→`mon` … 6→`sun`), kimlik `tarama-{arama.id}-{satir_no}`, `misfire_grace_time=3600, coalesce=True`, `args=[arama.id, satir_no]`.
  - `zamanlayici.program_tetikle(arama_id: int, satir_no: int) -> None`: satırın her sitesi için `sira.is_ekle(..., tetikleyen="program")`; `EklenemezHatasi` log'lanır.
  - `hatirlatmalari_yenile`: `arama.otomatik` ise hatırlatma kurmaz. `yenile_hepsi` her ikisini de yeniler.
  - `zamanlayici.kacanlari_kontrol() -> None` (`SessionLocal` ile `sira.kacanlari_ekle` + commit) ve `kacan_isini_kur(scheduler)`: 15 dakikada bir (`IntervalTrigger(minutes=15)`, kimlik `tarama-kacan`; `tarama_islerini_yenile` bu kimliği silmez). Bilgisayar uykudan uyanınca `misfire_grace_time`'ı aşan kaçanlar da böyle yakalanır.
  - `main.omur`: başlangıçta `kacanlari_kontrol()` ve `kacan_isini_kur(sch)` (işçi yeniden başlatma `yarim_kalanlari_kapat`'ı işçi yapar, Task 9).
  - Şemalar: `TaramaIsiCikti` (modelin tüm alanları + `arama_adi: str | None`), `ElleTaramaGirdi(arama_id: int, mod: Literal["hizli","detayli"], siteler: list[Literal["arabam","sahibinden"]] (en az 1), zorla: bool = False)`.
  - Uçlar (`/api/taramalar`):
    - `POST ""` → her site için `is_ekle(tetikleyen="elle")`; `AralikHatasi` → 409 `{"detail": mesaj, "zorla_gerekli": true}`; diğer `EklenemezHatasi` → 409; başarı → `list[TaramaIsiCikti]`.
    - `GET ""?adet=50&arama_id=` → yeni önce.
    - `POST "/{id}/iptal"` → `bekliyor` ise doğrudan `iptal`; `calisiyor`/`kullanici_bekleniyor` ise `iptal_istendi=True`.
    - `POST "/{id}/devam"` → yalnız `kullanici_bekleniyor` iken `devam_istendi=True`, değilse 409.
    - `POST "/giris"` → `is_ekle(None, "sahibinden", "giris", "elle", ...)`.
    - `GET "/ayarlar"` / `PUT "/ayarlar"` → `GenelTaramaAyarlari`.
    - `GET "/oturum"` → `{"sahibinden": oturum_oku(...)}` (şifre/e-posta asla dönmez).
  - `api/aramalar.py`: arama oluştur/güncelle sonrası `zamanlayici.yenile_hepsi()` zaten çağrılıyorsa aynen; yeni alanlar yazılır.
- [ ] **Step 1: Failing tests** (`TestClient`, mevcut `test_api.py` kurulumunu izle):
  - `test_elle_tarama_ekler`: POST `{arama_id, mod:"hizli", siteler:["arabam","sahibinden"]}` → 200, 2 iş `bekliyor`, `tetikleyen="elle"`.
  - `test_elle_tarama_aralik_409`: 1 saat önce biten iş varken → 409, `zorla_gerekli` true; `zorla:true` → 200.
  - `test_iptal_bekleyen_ve_calisan`: bekleyen → `iptal`; çalışan → `iptal_istendi` true, durum değişmez.
  - `test_devam_yalniz_bekleyen_iste`: `bekliyor` iş için devam → 409.
  - `test_ayarlar_put_get`: `gunluk_sayfa=12` yazılır, okunur.
  - `test_oturum_sifre_dondurmez`: yanıt JSON'unda `sifre` ya da `eposta` anahtarı yok.
  - `test_tarama_islerini_yenile` (BackgroundScheduler, başlatılmadan): otomatik arama 2 satır → 2 iş kimliği, `day_of_week` doğru; `otomatik=False` → 0.
  - `test_otomatik_aramada_hatirlatma_yok`: `otomatik=True` arama için `hatirlatmalari_yenile` → kimlik yok.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula, `main.py`'de router'ı ekle. **Step 4:** PASS + tüm testler.
- [ ] **Step 5:** Commit `feat(tarama): program tetikleme, elle tarama ve ayar API'si`.

---

### Task 6: Sayfa tanıma, sayfalama, açıklama bulma (saf)

**Files:**
- Create: `backend/app/tarama/sayfalar.py`, `backend/tests/ornekler/tarama/` (HTML sabitleri)
- Test: `backend/tests/test_tarama_sayfalar.py`

**Interfaces:**
- Produces:
  - `SayfaTuru = Literal["liste", "detay", "giris", "dogrulama", "bilinmiyor"]`
  - `sayfa_turu(site: str, url: str, baslik: str, metin_basi: str, html: str) -> SayfaTuru`:
    - `giris`: url `secure.sahibinden.com/giris` ile başlar, ya da `metin_basi` "giriş yapmanız gerekmektedir" içerir.
    - `dogrulama`: başlık "Bir dakika lütfen" / "Just a moment", ya da metin "Tarayıcınızı kontrol ediyoruz", ya da sahibinden url yolu `/cs/` ile başlar.
    - arabam `liste`: html `window.model` ve `"Documents"` içerir (okuyucu ayrıca doğrular); arabam `detay`: url `/ilan/` içerir ve `#tab-description` var.
    - sahibinden `liste`: `#searchResultsTable` var; `detay`: `#classifiedDescription` ya da `.classifiedDetail` var.
    - aksi `bilinmiyor`.
  - `sayfa_url(site: str, taban_url: str, sayfa_no: int) -> str`: arabam: `page` parametresini ayarlar (1 → parametre yok); sahibinden: `pagingOffset=(sayfa_no-1)*pagingSize` (`pagingSize` yoksa 20 ve eklenmez; varsa korunur). Diğer parametreler korunur.
  - `ACIKLAMA_SECICILERI = {"arabam": ["#tab-description", ".tab-description"], "sahibinden": ["#classifiedDescription", ".classifiedDescription"]}`
  - `aciklama_bul(site: str, html: str) -> str | None`: ilk eşleşen seçicinin metni, boşluklar sadeleşmiş; baştaki "Açıklama" başlığı atılır; 20 karakterden kısa → None; 20000 karakterde kesilir.
- [ ] **Step 1: Sabitler.** `tests/ornekler/tarama/`: `arabam_detay.html` (gerçek detay sayfasının `#tab-description` bölümü etrafında küçültülmüş hâli: satıcı adı, telefon, başlık, galeri adı silinmiş), `arabam_dogrulama.html` (`<title>Bir dakika lütfen...</title>`), `sahibinden_giris.html` (giriş uyarısı metniyle küçük sayfa), `sahibinden_detay.html` (`<div id="classifiedDescription">` içinde ≥ 20 karakter örnek metin; gerçek sayfa Task 10'da doğrulanınca güncellenir). arabam detay sabitini almak için Task 9 imajı henüz yoksa elle yazılmış eşdeğer yapı kullan, Task 10'da gerçeğiyle değiştir.
- [ ] **Step 2: Failing tests:**
  - `test_sahibinden_giris_tanir`: url `https://secure.sahibinden.com/giris?return_url=...` → `giris`.
  - `test_arabam_dogrulama_tanir`: başlık "Bir dakika lütfen..." → `dogrulama`.
  - `test_arabam_liste_ve_detay`: `window.model={"Documents":[]}` içeren html → `liste`; detay sabiti + `/ilan/` url → `detay`.
  - `test_bilinmiyor`: boş html → `bilinmiyor`.
  - `test_sayfa_url_arabam`: `...?fuel=LPG&take=50`, 3 → `page=3` eklenir, `fuel` ve `take` korunur; 1 → `page` yok.
  - `test_sayfa_url_sahibinden`: `...?pagingSize=50&price_max=500000`, 3 → `pagingOffset=100`; `pagingSize` yoksa 2 → `pagingOffset=20`.
  - `test_aciklama_bul_arabam`: sabitten metin, "Açıklama" başlığı yok, ≥ 20 karakter.
  - `test_aciklama_bul_kisa_none`: 10 karakterlik kutu → None.
- [ ] **Step 3:** FAIL. **Step 4:** Uygula (selectolax, `urllib.parse`). **Step 5:** PASS.
- [ ] **Step 6:** Commit `feat(tarama): sayfa türü, sayfalama ve açıklama okuma`.

---

### Task 7: Detay seçimi

**Files:**
- Create: `backend/app/tarama/secim.py`
- Test: `backend/tests/test_tarama_secim.py`

**Interfaces:**
- Consumes: `YakalamaSonucu` (birleşik), `Ilan`, `IlanDetayi`, `Degerleme`.
- Produces: `detay_adaylari(session, sonuc: YakalamaSonucu, gorulen_idler: list[int], kurallar: list[str], azami: int) -> list[Ilan]`:
  - `yeni` → `sonuc.yeni_ilanlar`; `fiyat_degisen` → `sonuc.dusenler` ilanları + bu taramada fiyatı değişen ilanlar (`FiyatGoruntusu` zamanı == `sonuc.yakalama.zaman`, ilk görüntü olmayan); `analizsiz` → `gorulen_idler` içinden `IlanDetayi` olmayan ya da `durum != "tamam"` olanlar; `hepsi` → `gorulen_idler`.
  - `ilgilenmiyorum` ve `satildi` ilanlar hariç; tekrarsız.
  - Sıra: `Degerleme.sapma_yuzde` küçükten büyüğe (piyasanın en altındaki önce; değerlemesi olmayanlar sonra), eşitlikte `ilk_gorulme` yeni önce.
  - `azami` kadar.
- [ ] **Step 1: Failing tests** (`yardimci.ilan_ekle` ile):
  - `test_yeni_ve_analizsiz_birlesir_tekrarsiz`.
  - `test_ilgilenmiyorum_haric`.
  - `test_analizli_ilan_secilmez`: `IlanDetayi(durum="tamam")` olan ilan `analizsiz` kuralında yok; `durum="hata"` olan var.
  - `test_siralama_sapmaya_gore`: sapma -15, -3, None → bu sırayla.
  - `test_azami_sinir`: 5 aday, azami 2 → 2.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula. **Step 4:** PASS.
- [ ] **Step 5:** Commit `feat(tarama): detaylı modda ilan seçimi`.

---

### Task 8: İşçi iş akışı (sahte tarayıcıyla)

**Files:**
- Create: `backend/app/tarama/isci.py`
- Modify: `backend/app/bildirim.py` (tarama metinleri)
- Test: `backend/tests/test_tarama_isci.py`

**Interfaces:**
- Consumes: Task 1–7, `kayit.yakalama_isle`, `kayit.sonuclari_birlestir`, `kayit.kayit_sonrasi`, `aciklama.analiz_et`, `bildirim.gonder`.
- Produces:
  - `@dataclass SayfaBilgisi: url: str; baslik: str; metin_basi: str; html: str`
  - `class Tarayici(Protocol)`: `ac(site: str) -> None` (site profiliyle tarayıcıyı açar), `kapat() -> None`, `git(url: str) -> SayfaBilgisi`, `oku(js_fonksiyon_adi: str) -> dict` (okuyucular.js'deki `arabamOku`/`sahibindenOku`'yu sayfada çalıştırır, dönüşü aynen), `yenile() -> SayfaBilgisi` (mevcut sayfanın son hâli), `giris_doldur(eposta: str, sifre: str) -> SayfaBilgisi`.
  - `@dataclass Ortam: session_factory: Callable[[], Session]; tarayici: Tarayici; bekle: Callable[[float], None]; simdi: Callable[[], datetime]; eposta: str | None; sifre: str | None; rastgele: Callable[[float, float], float] = random.uniform`
  - `isi_calistir(ortam: Ortam, is_id: int) -> None`: işin sonunda `bitti|hata|atlandi|iptal` ve sayaçlar yazılmış olur. Akış:
    1. `giris` modu → `_giris_akisi`.
    2. Arama linkleri: arabam `api.aramalar.arabam_linkleri(session, arama)`, sahibinden `arama.linkler["sahibinden"]`; link yoksa `atlandi`, sebep "Bu arama için sahibinden linki yok".
    3. Her link, sayfa 1..`azami_sayfa`: günlük sınır (`bugun_kullanilan` + `gunluk_sayfa`) doluysa dur, sebep "Günlük sayfa sınırı doldu"; `git(sayfa_url(...))`; `sayfa_turu`:
       - `dogrulama` → 30 sn içinde 5 sn aralıkla `yenile()`; geçmezse kullanıcı bekleme.
       - `giris` (sahibinden) → otomatik giriş (aşağıda); olmazsa kullanıcı bekleme.
       - `liste` → `oku(...)`; dönüşte `hata` varsa `yapı değişti`; değilse `yakalama_isle(session, arama, site, url, veri, simdi=is_baslangic)`, sayaçlar, `ilerleme=f"sayfa {n}/{azami}"`, commit.
       - `bilinmiyor` → iş `hata`, sebep "Sayfa tanınmadı"; `_hata_kaydet` **yalnız** `liste`/`bilinmiyor` için ve yalnız `oku` çıktısıyla (ham HTML değil) çağrılır; `giris` sayfası asla.
       - `erken_dur` ve sayfada yeni/fiyatı değişen yoksa ya da son sayfaya gelindiyse sonraki link. Sayfalar arası `bekle(rastgele(*sayfa_bekleme))`.
    4. `kayit_sonrasi(session, arama, sonuclari_birlestir(...))` → bildirim metni.
    5. `detayli` → `detay_adaylari(...)`, her biri için günlük detay sınırı kontrolü, `git(ilan.url)`, engel olursa 3'teki gibi, `aciklama_bul`; None → `aciklama_okunamayan += 1`; değilse `analiz_et(session, ilan, metin)` (`durum == "tamam"` ise `analiz_edilen += 1`), `ilerleme=f"detay {i}/{n}"`, `bekle(rastgele(*detay_bekleme))`. `aciklama_okunamayan / detay_acilan > 0.3` (en az 5 açılmışsa) → `sebep` "Açıklamaların çoğu okunamadı: sayfa yapısı değişmiş olabilir" ve bildirim (iş yine `bitti`).
    6. Her adımda `iptal_istendi` → `iptal`, tarayıcı kapanır.
    7. Bitişte tek bildirim: `bildirim.tarama_ozeti_metni(...)` (kayıt özeti + "N açıklama analiz edildi"), `arama.bildirim` açıksa `bildirim.kayit_bildirimi_gonder`. İş `hata` ile ya da günlük sınır yüzünden `atlandi` ile biterse ayrıca `bildirim.gonder(f"{arama.ad} · {site} taraması: {sebep}")` (aramanın bildirim ayarından bağımsız).
    - Tüm beklenmeyen hatalar → iş `hata`, sebep `f"{type(e).__name__}: {e}"[:300]`, tarayıcı kapanır, işçi çökmez.
  - Kullanıcı bekleme: `durum="kullanici_bekleniyor"`, `oturum_yaz(giris_istendi=...)`, bildirim `bildirim.kullanici_bekleniyor_metni(site, sebep)` (canlı görünüm linki `http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale`), 5 sn aralıkla `devam_istendi`/`iptal_istendi` yoklanır; `devam_istendi` → `yenile()` ve sayfa türü yeniden değerlendirilir (hâlâ engelse bekleme sürer); `kullanici_bekleme_dk` dolarsa `atlandi`, sebep "Kullanıcı beklendi, süre doldu".
  - Otomatik giriş (`giris_denenebilir_mi(oturum: dict, simdi) -> bool`: e-posta+şifre var, `basarisiz` değil, `son_deneme` 6 saatten eski ya da yok): `giris_doldur` → dönen sayfa `giris` değilse `oturum_yaz(son_giris=..., basarisiz=False)` ve devam; hâlâ `giris` ise `oturum_yaz(son_deneme=..., basarisiz=True)` ve kullanıcı bekleme. Elle giriş tamamlanınca (`giris` modunda devam sonrası sayfa giriş değil) `basarisiz=False`.
  - `_giris_akisi`: `git("https://secure.sahibinden.com/giris")`, otomatik giriş denenebilirse dener; değilse kullanıcı bekleme; sonuç `bitti` ya da `atlandi`.
- [ ] **Step 1: Failing tests** — `SahteTarayici`: url → `SayfaBilgisi` sözlüğü ve `oku` dönüşleri sırayla tanımlanır, çağrılar kaydedilir; `bekle` gerçek beklemez; `simdi` sabit.
  - `test_hizli_iki_sayfa_kaydeder`: arabam, `azami_sayfa=2`, `erken_dur=False`; iki `liste` sayfası (`tests/ornekler.py`'deki arabam örneğiyle) → iş `bitti`, `sayfa_sayisi=2`, iki `Yakalama`, `ilan_okunan` doğru, `bekle` 1 kez 20–40 arasıyla çağrıldı.
  - `test_erken_dur_yeni_yoksa`: ikinci taramada aynı sayfa → 1 sayfadan sonra durur.
  - `test_dogrulama_ekraninda_kullanici_beklenir`: sayfa `dogrulama` kalır; `devam_istendi` hiç gelmez → durum `atlandi`, sebep "Kullanıcı beklendi, süre doldu", `Yakalama` yok, bildirim 1 kez (monkeypatch `bildirim.gonder`).
  - `test_dogrulama_kendiliginden_gecerse_devam`: ilk `git` `dogrulama`, ilk `yenile` `liste` → `bitti`.
  - `test_otomatik_giris_basarili`: sahibinden `giris` → `giris_doldur` çağrılır, dönen `liste` → `bitti`; oturum `son_giris` dolu.
  - `test_otomatik_giris_basarisiz_tekrar_denemez`: `giris_doldur` `giris` döner → oturum `basarisiz=True`, kullanıcı bekleme; ikinci işte `giris_doldur` çağrılmaz.
  - `test_giris_sayfasi_hata_kaydina_yazilmaz`: monkeypatch `kayit._hata_kaydet` → `giris` senaryosunda hiç çağrılmaz; `caplog` metninde `sifre` değeri yok.
  - `test_detayli_aciklamalari_analiz_eder`: arabam detaylı, 1 liste sayfasından 3 yeni ilan, detay sayfaları sabitten → `detay_acilan=3`, monkeypatch `aciklama.ollama_cikar` → 3 `IlanDetayi`, `analiz_edilen=3`.
  - `test_ollama_hatasinda_tarama_devam_eder`: `ollama_cikar` hata fırlatır → `detay_acilan=3`, `analiz_edilen=0`, iş `bitti`.
  - `test_gunluk_sayfa_siniri`: `gunluk_sayfa=1`, bugün 1 sayfa kullanılmış → iş `atlandi`, sebep "Günlük sayfa sınırı doldu", `git` çağrılmadı, `bildirim.gonder` 1 kez.
  - `test_iptal_istendi`: ilk sayfadan sonra `iptal_istendi=True` (sahte `bekle` içinde ayarlanır) → `iptal`, `kapat` çağrıldı.
  - `test_beklenmeyen_hata_isciyi_cokertmez`: `git` `RuntimeError` → iş `hata`, sebep "RuntimeError: ...", `isi_calistir` fırlatmaz.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula (`isci.py` ve `bildirim.tarama_ozeti_metni(arama, birlesik_metin: str | None, is_: TaramaIsi) -> str | None`, `bildirim.kullanici_bekleniyor_metni(site: str, sebep: str) -> str`). **Step 4:** PASS + tüm testler.
- [ ] **Step 5:** Commit `feat(tarama): işçi iş akışı (hızlı/detaylı, engel, otomatik giriş)`.

---

### Task 9: Gerçek tarayıcı katmanı, işçi döngüsü, Docker

**Files:**
- Create: `backend/app/tarama/playwright_tarayici.py`, `backend/app/tarama/__main__.py`, `backend/Dockerfile.tarayici`, `backend/tarayici-baslat.sh`
- Modify: `docker-compose.yml`, `.env.example`, `backend/pyproject.toml` (+ `uv.lock`), `backend/app/config.py`

**Interfaces:**
- Consumes: `isci.Tarayici`, `isci.Ortam`, `isci.isi_calistir`, `sira.siradakini_al`, `sira.yarim_kalanlari_kapat`.
- Produces:
  - `PlaywrightTarayici(profil_koku: str, okuyucular_js: str)` `Tarayici`'yı uygular: `ac(site)` → `chromium.launch_persistent_context(f"{profil_koku}/{site}", headless=False, executable_path="/usr/bin/chromium", locale="tr-TR", timezone_id="Europe/Istanbul", viewport={"width":1366,"height":900})`; ek argüman ya da init script **yok**. `git` → `goto(wait_until="domcontentloaded", timeout=45000)` + 3 sn bekleme, `SayfaBilgisi` (`metin_basi` = `body.innerText` ilk 1000 karakter). `oku(ad)` → `page.evaluate(f"{okuyucular_js}\n{ad}()")`. `giris_doldur` → e-posta/şifre alanlarını doldurur, "Oturum açık kalsın" kutusunu işaretler, "E-posta ile giriş yap" düğmesine basar, `domcontentloaded` + 5 sn; seçiciler giriş sayfasında doğrulanır (Task 10), metin tabanlı (`get_by_label`, `get_by_role("button", name=...)`).
  - `config.Ayarlar`: `sahibinden_eposta: str | None = None`, `sahibinden_sifre: str | None = None`, `tarayici_profil: str = "/profil"`, `okuyucular_js: str = "/app/okuyucular.js"`.
  - `python -m app.tarama`: başlarken `yarim_kalanlari_kapat`; döngü: `siradakini_al` → varsa `isi_calistir`, yoksa 5 sn uyku; SIGTERM'de mevcut iş `iptal_istendi` gibi kapanır.
  - `Dockerfile.tarayici` (build context: repo kökü): `FROM python:3.12-slim`, apt `chromium xvfb xauth x11vnc novnc websockify fonts-dejavu`, uv ile bağımlılıklar (`--group tarayici`), `COPY backend/ /app`, `COPY extension/okuyucular.js /app/okuyucular.js`, `CMD ["sh", "/app/tarayici-baslat.sh"]`.
  - `tarayici-baslat.sh`: `Xvfb :99 -screen 0 1366x900x24 &`, `x11vnc -display :99 -forever -shared -nopw -localhost -quiet &`, `websockify --web /usr/share/novnc 6080 localhost:5900 &`, `DISPLAY=:99 exec python -m app.tarama`.
  - Compose: servis `tarayici` (`build: {context: ., dockerfile: backend/Dockerfile.tarayici}`, `env_file: .env`, `DATABASE_URL` ve `OLLAMA_URL` API ile aynı, `extra_hosts` aynı, `ports: ["127.0.0.1:6080:6080"]`, `volumes: [tarayici_profil:/profil, ./backend/data:/app/data]`, `shm_size: "1gb"`, `restart: unless-stopped`, `depends_on: db healthy`). `api` servisinin `environment`'ına `SAHIBINDEN_EPOSTA: ""` ve `SAHIBINDEN_SIFRE: ""` (env_file'ı ezer). Volume `tarayici_profil`.
  - `pyproject.toml`: `[dependency-groups] tarayici = ["playwright>=1.5"]` (API imajı etkilenmez). Playwright tarayıcı indirmez (`PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1`).
  - `.env.example`: `# sahibinden otomatik girişi (isteğe bağlı; yalnızca tarayıcı konteyneri kullanır)` + `SAHIBINDEN_EPOSTA=` + `SAHIBINDEN_SIFRE=`.
- [ ] **Step 1:** Kodu ve dosyaları yaz.
- [ ] **Step 2:** `cd .. && docker compose build tarayici` → başarılı. (`python:3.12-slim` yerelde; `docker image ls` ile kontrol.)
- [ ] **Step 3:** `docker compose up -d` → `docker compose ps` dört servis `Up`; `docker compose logs tarayici --tail 20` hata yok; `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:6080/vnc.html` → `200`.
- [ ] **Step 4:** `uv run pytest` tamamı PASS (gerçek katmanın birim testi yok; Task 10'da elle).
- [ ] **Step 5:** Commit `feat(tarama): Docker tarayıcı konteyneri, Playwright katmanı, işçi döngüsü`.

---

### Task 10: Gerçek sitelerde doğrulama ve sabitlerin güncellenmesi

**Files:**
- Modify: `backend/tests/ornekler/tarama/*.html`, gerekirse `backend/app/tarama/sayfalar.py`, `playwright_tarayici.py`

- [ ] **Step 1:** Bir arabam araması için `POST /api/taramalar` `{mod:"hizli", siteler:["arabam"], azami_sayfa 1 olan arama}` → iş `bitti`, `Yakalama` `tamam`, `okunan` ≈ 50. Canlı görünümde (`http://127.0.0.1:6080/vnc.html`) izle.
- [ ] **Step 2:** Aynı arama `detayli`, `azami_detay=3` → `detay_acilan=3`, `analiz_edilen` 3 (Ollama açık), ilan detay sayfasında analiz görünüyor. Bir detay sayfasının `#tab-description` bölümünü kişisel bilgilerden arındırıp `arabam_detay.html` sabitini gerçekle değiştir; testler PASS.
- [ ] **Step 3:** sahibinden: `.env`'de bilgiler varsa `POST /api/taramalar/giris` → oturum açılıyor mu; yoksa canlı görünümden elle. Giriş formu seçicileri ve `#classifiedDescription`, sayfalama (`pagingOffset`) gerçek sayfada doğrulanır, sabitler güncellenir. Engellenirse durumu kaydet (iş `atlandi`/`kullanici_bekleniyor`, sebep) ve kullanıcıya B yolu için bildir; uydurma düzeltme yapma.
- [ ] **Step 4:** `uv run pytest` PASS. Commit `test(tarama): gerçek sayfalardan sabitler`.

---

### Task 11: Web arayüzü (işlevsel ekranlar)

**Files:**
- Create: `web/app/taramalar/page.tsx`, `web/app/ayarlar/page.tsx`, `web/components/ProgramDuzenleyici.tsx`
- Modify: `web/lib/api.ts`, `web/components/AramaFormu.tsx`, `web/app/layout.tsx` (menüye "Taramalar", "Ayarlar"), arama detay sayfası (`web/app/aramalar/[id]`)

**Interfaces:**
- Consumes: Task 5 uçları.
- Produces (`web/lib/api.ts`): tipler `ProgramSatiri`, `AramaTaramaAyarlari`, `GenelTaramaAyarlari`, `TaramaIsi`; `AramaGirdi`'ye `otomatik`, `program`, `tarama_ayarlari`.
- Ekranlar:
  - **Taramalar:** üstte çalışan iş kartı (arama, site, mod, `ilerleme`, durum; `kullanici_bekleniyor` ise sebep + "Canlı görünümü aç" + "Devam" düğmeleri), altında sıradakiler ve geçmiş tablo (zaman, arama, site, mod, tetikleyen, durum, sayılar, sebep). 5 sn'de bir yenilenir. İptal düğmesi.
  - **Arama formu → "Otomatik tarama" bölümü:** aç/kapa; `ProgramDuzenleyici` (satır ekle/sil; gün düğmeleri Pzt–Paz, saat girişi, mod seçimi, site onay kutuları); `azami_sayfa`, `azami_detay`, detay seçimi onay kutuları, erken dur. Otomatik açıkken "bakma zamanı saatleri" alanı gizlenir ve "Hatırlatma gönderilmez, tarama özeti gelir" notu.
  - **Arama satırı/detayı:** "Şimdi tara: Hızlı / Detaylı" düğmeleri; 409 `zorla_gerekli` → "Bu arama X saat önce tarandı. Yine de tara?" onayı (sayfa içi, `confirm()` değil) → `zorla:true`.
  - **Ayarlar → Tarama:** genel ayar formu; sahibinden oturum durumu (son giriş, başarısız işareti); "sahibinden'e giriş yap" düğmesi → iş oluşturur ve canlı görünüm bağlantısını gösterir.
- [ ] **Step 1:** Uygula.
- [ ] **Step 2:** `cd web && npm run lint && npm run build` → hatasız.
- [ ] **Step 3:** `docker compose up -d --build web`; tarayıcıda: arama düzenle → program satırı ekle/kaydet/yeniden aç (değerler duruyor); "Şimdi tara: Hızlı" → Taramalar'da iş görünür ve ilerler; Ayarlar'da değer değiştir/kaydet.
- [ ] **Step 4:** Commit `feat(web): taramalar, program düzenleyici, tarama ayarları`.

---

### Task 12: Belgeler, son doğrulama, birleştirme

**Files:**
- Modify: `README.md`

- [ ] **Step 1:** README: "Nasıl çalışır" bölümüne otomatik tarama; kurulum adımına `tarayici` konteyneri, `.env` sahibinden bilgileri, canlı görünüm adresi, ilk girişin nasıl yapılacağı; kurallar (gizleme yok, doğrulamada bekler, sınırlar); eklentinin elle yol olarak kaldığı.
- [ ] **Step 2:** `cd backend && uv run pytest` → PASS; `cd web && npm run lint && npm run build` → hatasız; `docker compose up -d --build` → dört servis `Up`.
- [ ] **Step 3:** Programlı tetikleme denemesi: bir aramaya 2 dk sonrası için program satırı ekle, iş kendiliğinden `bekliyor` → `bitti` oluyor; bildirim geldi.
- [ ] **Step 4:** Commit `docs: otomatik tarama`; `git checkout main && git merge --no-ff otomatik-tarama && git push`.
