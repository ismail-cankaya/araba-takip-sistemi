import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import ai, sorular
from app.config import ayarlar
from app.db import get_session
from app.main import app
from app.models import Degerleme, IlanDetayi
from tests.yardimci import SIMDI, ilan_ekle


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def metin(liste):
    return " | ".join(liste)


def test_lpg_sorulari(session):
    ilan = ilan_ekle(session, 1, fiyat=400000, yakit="benzin_lpg")
    s = metin(sorular.kural_sorulari(ilan, None, None, SIMDI))
    assert "LPG" in s and "ruhsat" in s
    dizel = ilan_ekle(session, 2, fiyat=400000, yakit="dizel")
    assert "LPG" not in metin(sorular.kural_sorulari(dizel, None, None, SIMDI))


def test_tramer_biliniyorsa_sorulmaz(session):
    ilan = ilan_ekle(session, 1, fiyat=400000)
    assert "tramer" in metin(sorular.kural_sorulari(ilan, None, None, SIMDI)).lower()
    detay = {"hasar_kaydi": True, "tramer_tutari": 12500, "degisen_parcalar": ["kaput"],
             "lokal_boyali_parcalar": ["sol ön çamurluk"]}
    s = metin(sorular.kural_sorulari(ilan, detay, None, SIMDI))
    assert "Tramer kaydı var mı" not in s
    assert "12.500 TL" in s and "kaput" in s and "sol ön çamurluk" in s


def test_fiyat_dususunde_pazarlik_sorusu(session):
    ilan = ilan_ekle(session, 1, fiyat=400000, ilk=SIMDI - timedelta(days=40),
                     fiyatlar=[(SIMDI - timedelta(days=40), 450000), (SIMDI - timedelta(days=5), 400000)])
    s = metin(sorular.kural_sorulari(ilan, None, None, SIMDI))
    assert "1 kez düşürülmüş" in s and "40 gündür" in s


def test_cok_ucuzsa_neden_sorusu(session):
    ilan = ilan_ekle(session, 1, fiyat=300000)
    d = Degerleme(ilan_id=ilan.id, adil_deger=420000, alt=390000, ust=450000, sapma_yuzde=-28.6, orneklem=40, zaman=SIMDI)
    assert "piyasanın %29 altında" in metin(sorular.kural_sorulari(ilan, None, d, SIMDI))


def test_api_sorular_anahtarsiz(istemci, session, monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", None)
    ilan = ilan_ekle(session, 1, fiyat=400000)
    r = istemci.get(f"/api/ilanlar/{ilan.id}/sorular").json()
    assert r["kural"] and r["ai"] is None and r["ai_kullanilabilir"] is False
    assert istemci.post(f"/api/ilanlar/{ilan.id}/sorular/ai").status_code == 503


def test_ai_yaniti_onbellekte_ve_kisisel_veri_yok(istemci, session, monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", "x")
    cagrilar = []

    def sahte(sistem, kullanici, sema):
        cagrilar.append(kullanici)
        return {"sorular": ["Debriyaj seti ne zaman değişti?"]}

    monkeypatch.setattr(ai, "json_iste", sahte)
    ilan = ilan_ekle(session, 46155307, fiyat=400000, notu="Ahmet Bey 0532 111 22 33")
    session.add(IlanDetayi(ilan_id=ilan.id, metin_ozeti="x", alanlar={"tramer_tutari": 5000}, kaynak="kural",
                           durum="tamam", zaman=SIMDI))
    session.flush()
    for _ in range(2):
        r = istemci.post(f"/api/ilanlar/{ilan.id}/sorular/ai")
        assert r.status_code == 200, r.text
    assert len(cagrilar) == 1
    assert istemci.get(f"/api/ilanlar/{ilan.id}/sorular").json()["ai"] == ["Debriyaj seti ne zaman değişti?"]
    giden = cagrilar[0]
    assert "46155307" not in giden and "arabam.com" not in giden and "Ahmet" not in giden and "0532" not in giden
    assert "5000" in giden and "Renault" in giden


def _sahte_anthropic(stop_reason, metin, istekler):
    import anthropic
    import httpx2 as httpx

    def isle(istek):
        istekler.append(json.loads(istek.content))
        return httpx.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": metin}], "stop_reason": stop_reason, "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1}})
    return anthropic.Anthropic(api_key="x", http_client=httpx.Client(transport=httpx.MockTransport(isle)))


def test_json_iste_istek_ve_yanit(monkeypatch):
    istekler = []
    monkeypatch.setattr(ai, "istemci", lambda: _sahte_anthropic("end_turn", '{"sorular": ["a?"]}', istekler))
    assert ai.json_iste("s", "k", sorular.AI_SEMA) == {"sorular": ["a?"]}
    g = istekler[0]
    assert g["model"] == "claude-opus-5-5" and g["output_config"]["format"]["type"] == "json_schema"
    assert g["fallbacks"] == "default" and "thinking" not in g
    monkeypatch.setattr(ai, "istemci", lambda: _sahte_anthropic("refusal", "", istekler))
    with pytest.raises(ai.AiHatasi):
        ai.json_iste("s", "k", sorular.AI_SEMA)


def test_ai_onbellegi_gun_gectikce_bozulmaz():
    g = {"arac": {"marka": "Renault"}, "fiyat_tl": 1, "yayinda_gun_en_az": 3}
    assert sorular.girdi_ozeti(g) == sorular.girdi_ozeti({**g, "yayinda_gun_en_az": 9})
    assert sorular.girdi_ozeti(g) != sorular.girdi_ozeti({**g, "fiyat_tl": 2})
