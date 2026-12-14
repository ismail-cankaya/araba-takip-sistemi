from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import piyasa
from app.db import get_session
from app.main import app
from app.models import Degerleme
from tests.yardimci import SIMDI, ilan_ekle

G = lambda n: SIMDI - timedelta(days=n)  # noqa: E731


def _degerleme(session, ilan, sapma):
    session.add(Degerleme(ilan_id=ilan.id, adil_deger=1, alt=1, ust=1, sapma_yuzde=sapma, orneklem=30, zaman=SIMDI))
    session.flush()


@pytest.fixture
def pazar(session):
    clio = [ilan_ekle(session, n, fiyat=450000, ilk=G(40), fiyatlar=[(G(40), 500000), (G(5), 450000)])
            for n in (1, 2, 3)]
    for n in (4, 5, 6):
        ilan_ekle(session, n, fiyat=800000, ilk=G(40), model="Megane")
    ilan_ekle(session, 7, fiyat=300000, ilk=G(60), gorulme=G(20))  # yayından kalkmış: sayılır, fiyata girmez
    ilan_ekle(session, 8, fiyat=900000, marka="Fiat", model="Egea", ilk=G(1))  # yeni
    ilan_ekle(session, 9, fiyat=100000, ilgilenmiyorum=True)  # gizli
    _degerleme(session, clio[0], -10.0)
    _degerleme(session, clio[1], -5.0)
    return clio


def test_marka_ozetleri(session, pazar):
    o = piyasa.marka_ozetleri(session, simdi=SIMDI)
    renault, fiat = o["markalar"]
    assert renault["marka_anahtar"] == "renault" and fiat["marka_anahtar"] == "fiat"  # ilan sayısına göre
    assert (renault["adet"], renault["aktif_adet"], renault["model_sayisi"]) == (7, 6, 2)
    assert renault["medyan_fiyat"] == 625000 and renault["firsat"] == 1 and renault["yeni"] == 0
    # model bazında: Clio %-10, Megane %0, ilan sayısıyla ağırlıklı ortalama %-5
    assert renault["degisim_7"] == -5.0 and renault["degisim_30"] == -5.0
    assert fiat["degisim_7"] is None and fiat["yeni"] == 1  # 3'ten az ilanla değişim hesaplanmaz
    t = o["toplam"]
    assert (t["adet"], t["aktif_adet"], t["firsat"], t["yeni"]) == (8, 7, 1, 1)
    assert t["degisim_7"] == -5.0


def test_karisim_degisimi_fiyat_degisimi_sayilmaz(session):
    """Geçen hafta yalnız ucuz model vardı, bu hafta pahalı model de geldi: fiyatlar aynı kaldıysa değişim 0."""
    for n in (1, 2, 3):
        ilan_ekle(session, n, fiyat=400000, ilk=G(40))
    for n in (4, 5, 6):
        ilan_ekle(session, n, fiyat=900000, ilk=G(2), model="Megane")
    r = piyasa.marka_ozetleri(session, simdi=SIMDI)["markalar"][0]
    assert r["degisim_7"] == 0.0 and r["medyan_fiyat"] == 650000


def test_gizlenen_ilanlar_disarida(session, pazar):
    o = piyasa.marka_ozetleri(session, simdi=SIMDI, haric={pazar[0].id})
    assert o["markalar"][0]["firsat"] == 0 and o["markalar"][0]["adet"] == 6


def test_api(session, pazar):
    app.dependency_overrides[get_session] = lambda: session
    try:
        r = TestClient(app).get("/api/piyasa/marka-ozetleri")
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 200
    assert {m["marka_anahtar"] for m in r.json()["markalar"]} == {"renault", "fiat"}
    assert set(r.json()["toplam"]) >= {"adet", "medyan_fiyat", "degisim_7", "degisim_30", "firsat", "yeni"}
