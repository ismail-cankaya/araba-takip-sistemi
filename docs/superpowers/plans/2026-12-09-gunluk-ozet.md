# Günlük Özet Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Günün kayıtlarından kural tabanlı bir özet ve isteğe bağlı model yorumu üretip Telegram/push ile göndermek.
**Architecture:** `app/ozet.py` gerçekleri toplar ve metni yazar; model yalnızca yorum ekler ve sayı denetiminden geçer.
**Tech Stack:** FastAPI, SQLAlchemy, Alembic, APScheduler, Ollama/Anthropic, Next.js.
**Spec:** docs/superpowers/specs/2026-12-09-gunluk-ozet-design.md

## Global Constraints
- Ham açıklama, satıcı bilgisi, ilan linki/no buluta gitmez.
- Gün sınırı `ayarlar.saat_dilimi` (Europe/Istanbul) ile hesaplanır.
- Commit mesajlarında Claude etiketi yok.

## Review Focus
- Gece yarısına yakın kayıtlar: UTC/yerel gün sınırı.
- `ilgilenmiyorum` ilanlar özette çıkmamalı.
- Model kapalı/yanlış JSON: özet yine gönderilmeli.
- Yorumda girdide olmayan sayı: yorum atılmalı.
- Aynı gün iki kez oluşturma: tek satır.

### Task 1: Gerçekleri toplama ve metin
Files: `backend/app/ozet.py`, `backend/app/models.py` (GunlukOzet), `backend/alembic/versions/0006_ozet.py`, `backend/tests/test_ozet.py`
- [ ] Testler: `test_topla_yeni_firsat_dusen`, `test_ilgilenmiyorum_haric`, `test_yerel_gun_siniri`, `test_uyarilar`, `test_metin_linkli`, `test_bos_gun`
- [ ] `topla(session, gun: date, simdi) -> dict`, `metin(veri: dict, yorum: str | None) -> str`
- [ ] Commit

### Task 2: Model yorumu
Files: `backend/app/ozet.py`, `backend/tests/test_ozet.py`
- [ ] Testler: `test_sayilar_tutarli`, `test_yorum_uydurma_sayi_atilir`, `test_yorum_ollama_hatasi_none`, `test_yorum_girdisinde_link_yok`
- [ ] `yorum_girdisi(veri) -> dict`, `sayilar_tutarli(yorum, girdi) -> bool`, `yorum_uret(veri) -> tuple[str | None, str | None]`
- [ ] Commit

### Task 3: Kaydetme, zamanlama, API
Files: `backend/app/ozet.py`, `backend/app/zamanlayici.py`, `backend/app/main.py`, `backend/app/config.py`, `backend/app/api/ozetler.py`, `backend/app/semalar.py`
- [ ] Testler: `test_olustur_tek_satir`, `test_kayit_yoksa_gonderilmez`, `test_api_liste_ve_olustur`, `test_zamanlayici_isi`
- [ ] `olustur(session, gun, simdi, gonder: bool) -> GunlukOzet`; `ozet_isini_kur(scheduler)`
- [ ] Commit

### Task 4: Web sayfası
Files: `web/app/ozet/page.tsx`, `web/components/OzetSayfasi.tsx`, `web/app/layout.tsx`, README, `.env.example`
- [ ] lint + build temiz; canlı API ile elle doğrulama
- [ ] Commit
