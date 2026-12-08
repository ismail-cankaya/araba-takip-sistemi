# Faz 3 – Toplam sahip olma maliyeti: plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans.

**Spec:** docs/superpowers/specs/2026-12-09-faz3-maliyet-design.md

## Global Constraints
Faz 1/2 kısıtları; commit'lerde Claude etiketi yok.

## Review Focus
1. Motor hacmi çıkarılamayan ilan → MTV "bilinmiyor", toplam yine hesaplanır.
2. Kısmi ayar güncellemesi → diğer varsayılanlar korunur.
3. Elektrikli/bilinmeyen yakıt → yakıt kalemi "bilinmiyor", çökme yok.

### Task 1: Maliyet hesabı ve API
**Files:** `backend/app/maliyet.py`, `backend/app/api/maliyet.py`, `backend/app/models.py` (MaliyetAyari), `alembic/versions/0003_maliyet.py`, `tests/test_maliyet.py`.
**Produces:** `motor_hacmi(ilan) -> int|None`, `mtv(cc, model_yili, yil, tablolar) -> int|None`, `hesapla(ilan, ayarlar, simdi, yillik_km=None) -> dict`, `ayarlari_getir(session) -> dict`; `GET/PUT /api/maliyet/ayarlar`, `GET /api/ilanlar/{id}/maliyet?yillik_km=`.
- Testler: `test_motor_hacmi`, `test_mtv_yas_ve_hacim`, `test_lpg_yakit`, `test_toplam_ve_bilinmeyenler`, `test_api_ayarlar_kismi_guncelleme`, `test_api_ilan_maliyeti`.

### Task 2: Arayüz
**Files:** `web/lib/api.ts`, `web/components/MaliyetKarti.tsx`, `web/components/IlanDetaySayfasi.tsx`, `web/app/maliyet/page.tsx`, `web/components/MaliyetAyarlari.tsx`, `web/app/layout.tsx`, `README.md`.
- Doğrulama: lint, build, Docker'da sayfa 200, ekran görüntüsü.
