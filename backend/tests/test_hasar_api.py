from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import hasar
from app.db import get_session
from app.main import app
from tests.yardimci import ilan_ekle

KAPUT_DEGISEN = {"parcalar": {"kaput": "degisen"}, "diger": [], "tramer": None, "agir_hasar": None,
                 "cakismalar": [], "kaynaklar": ["site"]}
TEMIZ = {**KAPUT_DEGISEN, "parcalar": {"kaput": "orijinal"}}


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _tercih(session, eylem):
    hasar.tercih_kaydet(session, {**hasar.VARSAYILAN_TERCIH, "parcalar": {"kaput": "degisen"}, "eylem": eylem})


def test_liste_hasar_ve_ihlal(istemci, session):
    i = ilan_ekle(session, 1, fiyat=400000, hasar=KAPUT_DEGISEN)
    _tercih(session, "isaretle")
    r = istemci.get("/api/ilanlar").json()
    oge = next(o for o in r["ogeler"] if o["id"] == i.id)
    assert oge["hasar"]["parcalar"] == {"kaput": "degisen"} and oge["hasar_ihlal"] == ["kaput"]
    assert r["hasar_gizlenen"] == 0


def test_liste_gizler_ve_sayar(istemci, session):
    kotu = ilan_ekle(session, 1, fiyat=400000, hasar=KAPUT_DEGISEN)
    iyi = ilan_ekle(session, 2, fiyat=410000, hasar=TEMIZ)
    _tercih(session, "gizle")
    r = istemci.get("/api/ilanlar").json()
    assert [o["id"] for o in r["ogeler"]] == [iyi.id] and r["toplam"] == 1 and r["hasar_gizlenen"] == 1
    r = istemci.get("/api/ilanlar", params={"hasar_gizle": "false"}).json()
    assert {o["id"] for o in r["ogeler"]} == {kotu.id, iyi.id} and r["hasar_gizlenen"] == 0


def test_gizlenen_sayisi_diger_filtrelere_uyar(istemci, session):
    ilan_ekle(session, 1, fiyat=400000, hasar=KAPUT_DEGISEN, kaynak="sahibinden")
    _tercih(session, "gizle")
    assert istemci.get("/api/ilanlar", params={"kaynak": "arabam"}).json()["hasar_gizlenen"] == 0
    assert istemci.get("/api/ilanlar", params={"kaynak": "sahibinden"}).json()["hasar_gizlenen"] == 1


def test_takipteki_gizlenmez(istemci, session):
    i = ilan_ekle(session, 1, fiyat=400000, hasar=KAPUT_DEGISEN, takip=True)
    _tercih(session, "gizle")
    r = istemci.get("/api/ilanlar").json()
    assert [o["id"] for o in r["ogeler"]] == [i.id] and r["ogeler"][0]["hasar_ihlal"] == ["kaput"]


def test_bilgisi_olmayan_gizlenmez(istemci, session):
    i = ilan_ekle(session, 1, fiyat=400000)
    _tercih(session, "gizle")
    r = istemci.get("/api/ilanlar").json()
    assert [o["id"] for o in r["ogeler"]] == [i.id] and r["ogeler"][0]["hasar"] is None


def test_panel_gizli_ilani_gostermez(istemci, session):
    simdi = datetime.now(timezone.utc)
    from app.models import Degerleme

    kotu = ilan_ekle(session, 1, fiyat=400000, hasar=KAPUT_DEGISEN, ilk=simdi, gorulme=simdi)
    iyi = ilan_ekle(session, 2, fiyat=400000, ilk=simdi, gorulme=simdi, km=1,
                    hasar={"parcalar": {}, "boyasiz": True, "degisensiz": True})
    for i in (kotu, iyi):
        session.add(Degerleme(ilan_id=i.id, adil_deger=1, alt=1, ust=1, sapma_yuzde=-20.0, orneklem=30, zaman=simdi))
    session.flush()
    _tercih(session, "gizle")
    p = istemci.get("/api/panel").json()
    assert [o["id"] for o in p["firsatlar"]] == [iyi.id] and p["yeni_sayisi"] == 1 and p["firsat_sayisi"] == 1


def test_tercih_get_put(istemci):
    assert istemci.get("/api/hasar-tercihi").json() == hasar.VARSAYILAN_TERCIH
    yeni = {**hasar.VARSAYILAN_TERCIH, "parcalar": {"kaput": "degisen", "tavan": "boya"}, "en_cok_boyali": 2,
            "tramer_ust": 20000, "agir_hasar": True, "eylem": "gizle"}
    r = istemci.put("/api/hasar-tercihi", json=yeni)
    assert r.status_code == 200 and r.json() == yeni
    assert istemci.get("/api/hasar-tercihi").json() == yeni


@pytest.mark.parametrize("bozuk", [
    {"parcalar": {"camurluk": "degisen"}}, {"parcalar": {"kaput": "hepsi"}}, {"en_cok_degisen": -1},
    {"tramer_ust": -5}, {"eylem": "sil"},
])
def test_tercih_put_dogrular(istemci, bozuk):
    assert istemci.put("/api/hasar-tercihi", json={**hasar.VARSAYILAN_TERCIH, **bozuk}).status_code == 422
