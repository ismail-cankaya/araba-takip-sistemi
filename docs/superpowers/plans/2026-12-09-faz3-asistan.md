# Faz 3 – Asistan (devam): plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans.

**Spec:** docs/superpowers/specs/2026-12-09-faz3-asistan-design.md

## Global Constraints
Faz 1/2 kısıtları (kişisel veri ve ham metin saklanmaz, 127.0.0.1); commit'lerde Claude etiketi yok.

## Review Focus
1. Değerlemesi olmayan ilanda pazarlık → yine öneri, "piyasa değeri yok" gerekçesi.
2. Satıcı modunda yetersiz ilan (<30) → 200 ve açıklayıcı "yetersiz", hata değil.
3. Tramer metninde plaka/şasi → temizlenir, Ollama'ya gitmez.
4. Eğilimde haftalık veri <6 → "yetersiz veri".

### Task 1: Pazarlık asistanı
Files: `app/pazarlik.py`, `app/api/ilanlar.py` (GET /{id}/pazarlik), `tests/test_pazarlik.py`, web `components/PazarlikKarti.tsx`.
Produces: `oneri(ilan, d: Degerleme|None, detay: dict|None, simdi) -> dict` {acilis, hedef, vazgecme, indirim_yuzde, gerekceler[]}.
Tests: taban %3; uzun süre + acil + tramer birikimi; piyasa üstü; tavan %20; değerlemesiz; API.

### Task 2: Satıcı modu
Files: `app/degerleme.py` (GrupModeli: uydur/tahmin, _grup_degerle onu kullanır), `app/satici.py`, `app/api/piyasa.py` (POST /api/satici), `tests/test_satici.py`, web `app/satici/page.tsx`, `components/SaticiSayfasi.tsx`.
Produces: `GrupModeli.uydur(ilanlar) -> GrupModeli`, `.tahmin(yil, km, vites) -> (adil, alt, ust)`; `satici.degerle(session, marka_anahtar, model_anahtar, yil, km, vites, fiyat, simdi) -> dict`.
Tests: değer tahmini sentetik fiyata yakın; yetersiz ilan; kalkan ilanlardan gün tahmini; API.

### Task 3: Tramer/ekspertiz yorumlama
Files: `app/rapor.py`, `app/models.py` (RaporAnalizi), `alembic/versions/0004_rapor.py`, `app/api/ilanlar.py` (POST/GET /{id}/raporlar), `tests/test_rapor.py`, web `components/RaporKarti.tsx`.
Produces: `temizle(metin)`, `kural_cikar(tur, metin)`, `yorumla(tur, alanlar, ilan) -> list[str]`, `analiz_et(session, ilan, tur, metin, simdi) -> RaporAnalizi`.
Tests: plaka/şasi temizleme; kural tramer toplamı; yapısal parça yorumu; km farkı; Ollama hata yedeği; API (ham metin saklanmaz).

### Task 4: Ne zaman almalıyım + dokümantasyon
Files: `app/piyasa.py` (egilim), `tests/test_piyasa.py`, web `components/PiyasaSayfasi.tsx`, `README.md`.
Produces: `egilim(haftalik: list[dict]) -> dict` {durum, aylik_yuzde, adet_degisim, yorum}.
Tests: düşen, yatay, yetersiz.
