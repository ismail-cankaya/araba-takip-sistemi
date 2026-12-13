from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.db import get_session
from app.main import app
from app import piyasa
from tests.yardimci import SIMDI, ilan_ekle

G = lambda n: SIMDI - timedelta(days=n)  # noqa: E731


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def pazar(session):
    ilan_ekle(session, 1, fiyat=420000, ilk=G(21), fiyatlar=[(G(21), 500000), (G(7), 420000)])
    ilan_ekle(session, 2, fiyat=400000, ilk=G(21))
    ilan_ekle(session, 3, fiyat=700000, ilk=G(7))
    ilan_ekle(session, 4, fiyat=300000, ilk=G(50), gorulme=G(20))  # muhtemelen kalktı
    ilan_ekle(session, 5, fiyat=900000, marka="Fiat", model="Egea")


def test_haftalik_medyan_fiyat_gecmisinden(session, pazar):
    p = piyasa.ozet(session, "renault", "clio", simdi=SIMDI)
    hafta = {h["hafta"].isoformat(): h for h in p["haftalik"]}
    assert hafta["2026-11-16"]["medyan"] == 400000 and hafta["2026-11-16"]["adet"] == 3
    assert hafta["2026-11-30"]["medyan"] == 420000 and hafta["2026-11-30"]["adet"] == 3
    assert hafta["2026-12-07"]["adet"] == 3
    assert p["aktif_adet"] == 3 and p["medyan_fiyat"] == 420000
    assert sorted(d["fiyat"] for d in p["dagilim"]) == [400000, 420000, 700000]


def test_kalkan_ilan_tahmini(session, pazar):
    p = piyasa.ozet(session, "renault", "clio", simdi=SIMDI)
    assert p["kalkan_adet"] == 1 and p["ortalama_yayin_gun"] == 30


def test_api_modeller_ve_ozet(istemci, pazar):
    modeller = istemci.get("/api/piyasa/modeller").json()
    assert modeller[0] == {"marka": "Renault", "model": "Clio", "marka_anahtar": "renault",
                           "model_anahtar": "clio", "adet": 4}
    r = istemci.get("/api/piyasa", params={"marka_anahtar": "renault", "model_anahtar": "clio"})
    assert r.status_code == 200 and r.json()["kalkan_adet"] == 1
    assert r.json()["egilim"]["durum"] in ("yetersiz", "yatay", "dusuyor", "yukseliyor")
    assert istemci.get("/api/piyasa", params={"marka_anahtar": "yok", "model_anahtar": "yok"}).json()["aktif_adet"] == 0


def _haftalar(medyanlar, adet=20):
    from datetime import date, timedelta
    bas = date(2026, 10, 5)
    return [{"hafta": bas + timedelta(weeks=n), "medyan": m, "adet": adet + n} for n, m in enumerate(medyanlar)]


def test_egilim_dusen():
    e = piyasa.egilim(_haftalar([500000 * 0.99 ** n for n in range(8)]))
    assert e["durum"] == "dusuyor" and e["aylik_yuzde"] == pytest.approx(-4.3, abs=0.3)
    assert e["adet_degisim"] == 7 and "beklemek" in e["yorum"]


def test_egilim_yatay_ve_yukselen():
    assert piyasa.egilim(_haftalar([400000, 401000, 399000, 400000, 400500, 399500]))["durum"] == "yatay"
    assert piyasa.egilim(_haftalar([400000 * 1.01 ** n for n in range(6)]))["durum"] == "yukseliyor"


def test_egilim_yetersiz():
    e = piyasa.egilim(_haftalar([400000] * 5))
    assert e["durum"] == "yetersiz" and e["aylik_yuzde"] is None and "6 hafta" in e["yorum"]


def test_egilim_az_ilanli_haftalar_sayilmaz():
    h = _haftalar([400000] * 8)
    h[0]["medyan"], h[0]["adet"] = 250000, 2  # tek bir eski ucuz ilan
    h[1]["medyan"], h[1]["adet"] = 260000, 3
    e = piyasa.egilim(h)
    assert e["durum"] == "yatay" and e["hafta_sayisi"] == 6
    assert piyasa.egilim([{**x, "adet": 2} for x in _haftalar([400000] * 8)])["durum"] == "yetersiz"


def test_markalar(session, pazar):
    assert piyasa.markalar(session) == [
        {"marka": "Renault", "marka_anahtar": "renault", "model_sayisi": 1, "adet": 4},
        {"marka": "Fiat", "marka_anahtar": "fiat", "model_sayisi": 1, "adet": 1},
    ]


def test_modeller_marka_filtresi(session, pazar):
    assert [m["model"] for m in piyasa.modeller(session, "fiat")] == ["Egea"]
    assert len(piyasa.modeller(session)) == 2


def test_yil_bantlari():
    b = piyasa.yil_bantlari([(2010, 100), (2010, 200), (2010, 300), (2010, 400), (2010, 500), (2012, 900), (None, 1)])
    assert [x["yil"] for x in b] == [2010, 2012]
    assert b[0] == {"yil": 2010, "adet": 5, "en_dusuk": 100, "dusuk_ust": 200, "ortanca": 300, "yuksek_alt": 400,
                    "en_yuksek": 500, "az_veri": False}
    assert b[1] == {"yil": 2012, "adet": 1, "en_dusuk": 900, "dusuk_ust": None, "ortanca": 900, "yuksek_alt": None,
                    "en_yuksek": 900, "az_veri": True}


def test_api_markalar_ve_yillar(istemci, pazar):
    r = istemci.get("/api/piyasa/markalar")
    assert r.status_code == 200 and r.json()[0]["marka_anahtar"] == "renault"
    assert [m["model"] for m in istemci.get("/api/piyasa/modeller", params={"marka_anahtar": "fiat"}).json()] == ["Egea"]
    p = istemci.get("/api/piyasa", params={"marka_anahtar": "renault", "model_anahtar": "clio"}).json()
    assert p["yillar"][0]["yil"] == 2014 and p["yillar"][0]["adet"] == 3 and p["yillar"][0]["az_veri"] is True
    assert istemci.get("/api/piyasa", params={"marka_anahtar": "yok", "model_anahtar": "yok"}).json()["yillar"] == []
