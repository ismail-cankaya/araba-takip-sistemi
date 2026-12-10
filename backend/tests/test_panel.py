from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.db import get_session
from app.main import app
from app.models import Arama, TaramaIsi
from tests.test_api import _uc_ilan
from tests.yardimci import ilan_ekle


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_panel_sayilar_ve_listeler(istemci, session):
    yeni, dusen, _ = _uc_ilan(session)
    simdi = datetime.now(timezone.utc)
    ilan_ekle(session, 4, fiyat=350000, ilk=simdi, gorulme=simdi, ilgilenmiyorum=True)
    p = istemci.get("/api/panel").json()
    assert p["yeni_sayisi"] == 1 and p["dusen_sayisi"] == 1 and p["firsat_sayisi"] == 0
    assert [i["id"] for i in p["dusenler"]] == [dusen.id] and p["dusenler"][0]["dusus_yuzde"] == 10.0
    assert [i["id"] for i in p["yeniler"]] == [yeni.id]
    assert p["aktif_tarama"] is None and p["sonraki_tarama"] is None


def test_panel_aktif_tarama(istemci, session):
    a = Arama(ad="Clio", filtreler={}, linkler={}, saatler=[])
    session.add(a)
    session.flush()
    i = TaramaIsi(arama_id=a.id, site="arabam", mod="hizli", tetikleyen="elle", durum="calisiyor",
                  planlanan=datetime.now(timezone.utc))
    session.add(i)
    session.flush()
    p = istemci.get("/api/panel").json()
    assert p["aktif_tarama"]["id"] == i.id and p["aktif_tarama"]["arama_adi"] == "Clio"
    i.durum = "bitti"
    session.flush()
    assert istemci.get("/api/panel").json()["aktif_tarama"] is None


def test_panel_sonraki_tarama(istemci, session):
    satir = {"gunler": [0, 1, 2, 3, 4, 5, 6], "saat": "09:00", "mod": "hizli", "siteler": ["arabam"]}
    session.add(Arama(ad="Kapalı", filtreler={}, linkler={}, saatler=[], otomatik=False, program=[satir]))
    session.flush()
    assert istemci.get("/api/panel").json()["sonraki_tarama"] is None
    session.add(Arama(ad="Egea", filtreler={}, linkler={}, saatler=[], otomatik=True, aktif=True,
                      program=[satir, {**satir, "saat": "21:30", "mod": "detayli"}]))
    session.flush()
    s = istemci.get("/api/panel").json()["sonraki_tarama"]
    assert s["arama_adi"] == "Egea" and s["mod"] in ("hizli", "detayli")
    assert datetime.fromisoformat(s["zaman"]) > datetime.now(timezone.utc)
