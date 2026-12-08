import pytest
from fastapi.testclient import TestClient

from app import maliyet
from app.db import get_session
from app.main import app
from app.models import Ilan
from tests.yardimci import SIMDI, ilan_ekle


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def ilan(**k):
    v = dict(model_adi="Renault Clio 1.2 Joy", seri=None, yil=2014, km=168000, yakit="benzin_lpg", son_fiyat=400000)
    v.update(k)
    return Ilan(**v)


def test_motor_hacmi():
    assert maliyet.motor_hacmi(ilan()) == 1200
    assert maliyet.motor_hacmi(ilan(model_adi="Volkswagen Passat", seri="1.6 TDI Comfortline")) == 1600
    assert maliyet.motor_hacmi(ilan(model_adi="Fiat Egea 1.3 Multijet Easy")) == 1300
    assert maliyet.motor_hacmi(ilan(model_adi="Renault Clio Joy")) is None


def test_mtv_yas_ve_hacim():
    t = maliyet.VARSAYILAN["mtv"]
    assert maliyet.mtv(1200, 2014, 2026, t) == 1689   # 13 yaş
    assert maliyet.mtv(1200, 2008, 2026, t) == 593    # 19 yaş
    assert maliyet.mtv(1600, 2018, 2026, t) == 4354   # 9 yaş
    assert maliyet.mtv(1800, 2019, 2026, t) == 8948   # 2018+ tarifesi
    assert maliyet.mtv(1800, 2015, 2026, t) == 4957   # 2017 öncesi tarifesi, 12 yaş
    assert maliyet.mtv(None, 2015, 2026, t) is None


def test_lpg_yakit():
    s = maliyet.hesapla(ilan(), maliyet.VARSAYILAN, SIMDI)
    yakit = next(k for k in s["kalemler"] if k["anahtar"] == "yakit")
    # 13.500 km LPG (9 L, 46,50) + 1.500 km benzin (7 L, 72,70)
    assert yakit["tutar"] == round(13500 / 100 * 9 * 46.5 + 1500 / 100 * 7 * 72.7)


def test_toplam_ve_bilinmeyenler():
    s = maliyet.hesapla(ilan(model_adi="Renault Clio", yakit="elektrik"), maliyet.VARSAYILAN, SIMDI, yillik_km=10000)
    bilinmeyen = {k["anahtar"] for k in s["kalemler"] if k["tutar"] is None}
    assert bilinmeyen == {"mtv", "yakit"}
    assert s["yillik_toplam"] == sum(k["tutar"] or 0 for k in s["kalemler"])
    assert s["aylik"] == round(s["yillik_toplam"] / 12) and s["yillik_km"] == 10000
    bakim = next(k for k in s["kalemler"] if k["anahtar"] == "bakim")
    assert bakim["tutar"] == 15000 + 10000  # 168.000 km > 150.000


def test_api_ayarlar_kismi_guncelleme(istemci):
    assert istemci.get("/api/maliyet/ayarlar").json()["yillik_km"] == 15000
    r = istemci.put("/api/maliyet/ayarlar", json={"yillik_km": 20000, "yakit_fiyatlari": {"lpg": 40}})
    assert r.status_code == 200, r.text
    a = istemci.get("/api/maliyet/ayarlar").json()
    assert a["yillik_km"] == 20000 and a["yakit_fiyatlari"]["lpg"] == 40 and a["yakit_fiyatlari"]["benzin"] == 72.7
    assert a["mtv"] == maliyet.VARSAYILAN["mtv"]


def test_api_ilan_maliyeti(istemci, session):
    i = ilan_ekle(session, 1, fiyat=400000, yil=2014, km=168000)
    s = istemci.get(f"/api/ilanlar/{i.id}/maliyet", params={"yillik_km": 12000}).json()
    assert s["yillik_km"] == 12000 and s["yillik_toplam"] > 0
    assert istemci.get("/api/ilanlar/999999/maliyet").status_code == 404
