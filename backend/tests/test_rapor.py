import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import aciklama, rapor
from app.db import get_session
from app.main import app
from app.models import RaporAnalizi
from tests.test_aciklama import ollama_sahte
from tests.yardimci import SIMDI, ilan_ekle

TRAMER = ("34 ABC 123 plakalı araç, şasi no VF1RJA00123456789\n"
          "12.03.2021 Hasar tutarı: 8.500,00 TL\n05.06.2023 Hasar tutarı 14.250 TL")
EKSPERTIZ = ("Kaput: Boyalı\nTavan: Değişen\nSol ön çamurluk: Lokal boyalı\nSağ arka kapı: Orijinal\n"
             "Kilometre: 190.250 km")


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_plaka_ve_sasi_temizlenir():
    t = rapor.temizle(TRAMER)
    assert "34 ABC 123" not in t and "VF1RJA00123456789" not in t
    assert "[plaka]" in t and "[şasi]" in t and "8.500,00 TL" in t


def test_kural_tramer_toplami():
    a = rapor.kural_cikar("tramer", rapor.temizle(TRAMER))
    assert a["toplam_tramer"] == 22750 and len(a["kayitlar"]) == 2


def test_kural_ekspertiz_parcalar():
    a = rapor.kural_cikar("ekspertiz", EKSPERTIZ)
    durum = {p["parca"]: p["durum"] for p in a["parcalar"]}
    assert durum == {"kaput": "boyali", "tavan": "degisen", "sol ön çamurluk": "lokal_boyali",
                     "sağ arka kapı": "orijinal"}
    assert a["km"] == 190250


def test_yorumlar(session):
    i = ilan_ekle(session, 1, fiyat=400000, km=168000)
    a = {"toplam_tramer": 60000, "kayitlar": [{"tarih": None, "tutar": 60000}], "km": 190250,
         "agir_hasar": None, "notlar": [],
         "parcalar": [{"parca": "tavan", "durum": "degisen"}, {"parca": "kaput", "durum": "boyali"}]}
    y = " | ".join(rapor.yorumla(a, i))
    assert "%15" in y and "Yapısal" in y and "tavan" in y and "190.250" in y and "168.000" in y
    temiz = rapor.yorumla({"toplam_tramer": None, "kayitlar": [], "parcalar": [], "km": None,
                           "agir_hasar": None, "notlar": []}, i)
    assert temiz and "olumsuz" in temiz[0]


def test_ollama_hatasinda_kural_kalir(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    i = ilan_ekle(session, 2, fiyat=400000)
    r = rapor.analiz_et(session, i, "tramer", TRAMER, SIMDI)
    assert r.durum == "hata" and r.kaynak == "kural" and r.alanlar["toplam_tramer"] == 22750


def test_ollama_sonucu_ve_gizlilik(session, monkeypatch):
    cagrilar = []
    model = {"kayitlar": [{"tarih": "2021-03-12", "tutar": 8500}, {"tarih": "2023-06-05", "tutar": 14250}],
             "toplam_tramer": 22750, "parcalar": [], "km": None, "agir_hasar": False, "notlar": ["iki kayıt"]}
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte(model, cagrilar=cagrilar))
    i = ilan_ekle(session, 3, fiyat=400000)
    r = rapor.analiz_et(session, i, "tramer", TRAMER, SIMDI)
    assert r.durum == "tamam" and r.kaynak.startswith("ollama:") and r.alanlar["agir_hasar"] is False
    giden = json.dumps(cagrilar, ensure_ascii=False)
    assert "34 ABC 123" not in giden and "VF1RJA00123456789" not in giden


def test_api(istemci, session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    i = ilan_ekle(session, 4, fiyat=400000, km=168000)
    r = istemci.post(f"/api/ilanlar/{i.id}/raporlar", json={"tur": "ekspertiz", "metin": EKSPERTIZ})
    assert r.status_code == 200, r.text
    assert any("Yapısal" in y for y in r.json()["yorumlar"])
    liste = istemci.get(f"/api/ilanlar/{i.id}/raporlar").json()
    assert len(liste) == 1 and liste[0]["tur"] == "ekspertiz"
    kayit = session.scalar(select(RaporAnalizi))
    assert "Kaput: Boyalı" not in json.dumps(kayit.alanlar, ensure_ascii=False)
    assert istemci.post(f"/api/ilanlar/{i.id}/raporlar", json={"tur": "x", "metin": EKSPERTIZ}).status_code == 422
    assert istemci.post("/api/ilanlar/999999/raporlar", json={"tur": "tramer", "metin": TRAMER}).status_code == 404


def test_bos_kayitlar_atilir():
    a = rapor._dogrula({"kayitlar": [{"tarih": "null", "tutar": 0}], "toplam_tramer": 0, "parcalar": [],
                        "km": None, "agir_hasar": False, "notlar": []})
    assert a["kayitlar"] == [] and a["toplam_tramer"] is None
    b = rapor._dogrula({"kayitlar": [{"tarih": "null", "tutar": 5000}], "toplam_tramer": None, "parcalar": [],
                        "km": None, "agir_hasar": None, "notlar": []})
    assert b["kayitlar"] == [{"tarih": None, "tutar": 5000}] and b["toplam_tramer"] == 5000


def test_boyali_marspiyel_ciddi_sayilmaz(session):
    i = ilan_ekle(session, 9, fiyat=400000)
    bos = {"toplam_tramer": None, "kayitlar": [], "km": None, "agir_hasar": None, "notlar": []}
    y = " | ".join(rapor.yorumla({**bos, "parcalar": [{"parca": "sol marşpiyel", "durum": "boyali"}]}, i))
    assert "Yapısal" not in y and "Sol marşpiyel boyalı" in y
    y = " | ".join(rapor.yorumla({**bos, "parcalar": [{"parca": "sol marşpiyel", "durum": "degisen"}]}, i))
    assert "Yapısal" in y
