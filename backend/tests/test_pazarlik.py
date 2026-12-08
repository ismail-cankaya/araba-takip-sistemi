from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import pazarlik
from app.db import get_session
from app.main import app
from app.models import Degerleme, IlanDetayi
from tests.yardimci import SIMDI, ilan_ekle


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def degerleme(ilan, adil):
    return Degerleme(ilan_id=ilan.id, adil_deger=adil, alt=adil - 20000, ust=adil + 20000,
                     sapma_yuzde=round((ilan.son_fiyat - adil) / adil * 100, 1), orneklem=40, zaman=SIMDI)


def test_taban_indirim(session):
    i = ilan_ekle(session, 1, fiyat=400000)
    o = pazarlik.oneri(i, degerleme(i, 400000), None, SIMDI)
    assert o["indirim_yuzde"] == 3
    assert o["hedef"] == 388000 and o["acilis"] == 372000 and o["vazgecme"] == 394000
    assert any("piyasa fiyatında" in g for g in o["gerekceler"])


def test_birikimli_indirim(session):
    i = ilan_ekle(session, 2, fiyat=400000, ilk=SIMDI - timedelta(days=65),
                  fiyatlar=[(SIMDI - timedelta(days=65), 430000), (SIMDI - timedelta(days=20), 410000),
                            (SIMDI - timedelta(days=5), 400000)])
    detay = {"acil": True, "pazarlik": True, "tramer_tutari": 15000, "hasar_kaydi": True}
    o = pazarlik.oneri(i, degerleme(i, 400000), detay, SIMDI)
    # 3 taban + 2 + 2 (65 gün) + 2 acil + 1 pazarlık + 3 tramer + 2 düşüş
    assert o["indirim_yuzde"] == 15
    assert len(o["gerekceler"]) >= 6


def test_piyasanin_ustu_ve_tavan(session):
    i = ilan_ekle(session, 3, fiyat=500000)
    o = pazarlik.oneri(i, degerleme(i, 450000), None, SIMDI)  # %11,1 üstünde
    assert o["indirim_yuzde"] == pytest.approx(14.1, abs=0.1)
    j = ilan_ekle(session, 4, fiyat=600000, ilk=SIMDI - timedelta(days=90))
    o = pazarlik.oneri(j, degerleme(j, 450000), {"acil": True, "hasar_kaydi": True}, SIMDI)
    assert o["indirim_yuzde"] == 20
    assert o["hedef"] == 480000


def test_degerlemesiz(session):
    i = ilan_ekle(session, 5, fiyat=300000)
    o = pazarlik.oneri(i, None, None, SIMDI)
    assert o["indirim_yuzde"] == 3
    assert any("Piyasa değeri yok" in g for g in o["gerekceler"])


def test_api(istemci, session):
    i = ilan_ekle(session, 6, fiyat=300000)
    session.add(IlanDetayi(ilan_id=i.id, metin_ozeti="x", alanlar={"acil": True}, kaynak="kural",
                           durum="tamam", zaman=SIMDI))
    session.flush()
    o = istemci.get(f"/api/ilanlar/{i.id}/pazarlik").json()
    assert o["indirim_yuzde"] == 5 and o["hedef"] == 285000
    assert istemci.get("/api/ilanlar/999999/pazarlik").status_code == 404
