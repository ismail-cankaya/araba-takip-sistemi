from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import satici
from app.db import get_session
from app.degerleme import GrupModeli
from app.main import app
from tests.yardimci import SIMDI, ilan_ekle, pazar_ekle, sentetik_fiyat


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_grup_modeli_tahmin(session):
    model = GrupModeli.uydur(pazar_ekle(session))
    adil, alt, ust = model.tahmin(2015, 120000, "duz")
    assert adil == pytest.approx(sentetik_fiyat(2015, 120000), rel=0.05)
    assert alt <= adil <= ust


def test_yetersiz(session):
    pazar_ekle(session, adet=10)
    s = satici.degerle(session, "renault", "clio", 2015, 120000, "duz", None, SIMDI)
    assert s == {"yeterli": False, "orneklem": 10, "gereken": 30}


def kalkanlar(session):
    kalkis = SIMDI - timedelta(days=61)
    for n in range(20):
        ucuz = n < 10
        yil, km = 2012 + n % 5, 100000 + n * 5000
        gun = 7 if ucuz else 40
        ilan_ekle(session, 5000 + n, yil=yil, km=km, fiyat=int(sentetik_fiyat(yil, km) * (0.9 if ucuz else 1.1)),
                  gorulme=kalkis, ilk=kalkis - timedelta(days=gun))


def test_deger_ve_gun_tahmini(session):
    pazar_ekle(session)
    kalkanlar(session)
    p = sentetik_fiyat(2015, 120000)
    ucuz = satici.degerle(session, "renault", "clio", 2015, 120000, "duz", int(p * 0.9), SIMDI)
    assert ucuz["yeterli"] and ucuz["orneklem"] == 40
    assert ucuz["sapma_yuzde"] == pytest.approx(-10, abs=4)
    assert ucuz["tahmini_gun"] == 7 and ucuz["gun_orneklem"] == 10
    pahali = satici.degerle(session, "renault", "clio", 2015, 120000, "duz", int(p * 1.1), SIMDI)
    assert pahali["tahmini_gun"] == 40
    assert pahali["daha_ucuz_benzer"] >= ucuz["daha_ucuz_benzer"]


def test_kalkan_az_ise_gun_yok(session):
    pazar_ekle(session)
    s = satici.degerle(session, "renault", "clio", 2015, 120000, "duz", 500000, SIMDI)
    assert s["tahmini_gun"] is None and s["gun_orneklem"] == 0


def test_api(istemci, session):
    pazar_ekle(session)
    r = istemci.post("/api/satici", json={"marka_anahtar": "renault", "model_anahtar": "clio", "yil": 2015,
                                          "km": 120000, "vites": "duz", "fiyat": 450000})
    assert r.status_code == 200, r.text
    assert r.json()["adil_deger"] > 0
    assert istemci.post("/api/satici", json={"marka_anahtar": "x", "model_anahtar": "y", "yil": 2015,
                                             "km": 1}).json()["yeterli"] is False
