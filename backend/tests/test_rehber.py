import pytest
from fastapi.testclient import TestClient

from app import rehber
from app.db import get_session
from app.main import app
from tests.yardimci import SIMDI, ilan_ekle, pazar_ekle, sentetik_fiyat

HASARSIZ = {"parcalar": {}, "boyasiz": True, "degisensiz": True}
DEGISENLI = {"parcalar": {"kaput": "degisen"}, "boyasiz": True, "degisensiz": False}
BOYALI = {"parcalar": {"kaput": "boyali"}, "boyasiz": False, "degisensiz": True}


def _hepsi(session, **k):
    sonuc, sayfa = [], 1
    while True:
        r = rehber.firsatlar(session, "renault", "clio", sayfa=sayfa, simdi=SIMDI, **k)
        if not r["ilanlar"]:
            return sonuc
        sonuc += r["ilanlar"]
        sayfa += 1


def test_hasar_sinifi():
    assert rehber.hasar_sinifi(None) == "bilinmiyor"
    assert rehber.hasar_sinifi({"agir_hasar": True, "parcalar": {}}) == "agir"
    assert rehber.hasar_sinifi({"parcalar": {"kaput": "degisen", "tavan": "boyali"}}) == "degisenli"
    assert rehber.hasar_sinifi({"parcalar": {"kaput": "lokal"}}) == "boyali"
    assert rehber.hasar_sinifi(HASARSIZ) == "hasarsiz"
    assert rehber.hasar_sinifi({"parcalar": {}, "boyasiz": False, "degisensiz": True}) == "bilinmiyor"


def test_fiyat_kategorisi():
    k = rehber.fiyat_kategorisi
    assert [k(-10), k(-5), k(-3), k(0), k(3), k(10), k(10.1)] == [
        "cok_uygun", "uygun", "uygun", "piyasa", "pahali", "pahali", "cok_pahali"]


def test_firsatlar_siralama_ve_sayfalama(session):
    pazar_ekle(session, adet=40)
    ilk = rehber.firsatlar(session, "renault", "clio", simdi=SIMDI)
    assert ilk["toplam"] == 40 and len(ilk["ilanlar"]) == 10 and ilk["not"] is None
    hepsi = _hepsi(session)
    sapmalar = [i["sinif_sapma_yuzde"] for i in hepsi]
    assert sapmalar == sorted(sapmalar)
    assert len({i["id"] for i in hepsi}) == 40
    assert rehber.firsatlar(session, "renault", "clio", sayfa=5, simdi=SIMDI)["ilanlar"] == []


def test_esik_yok_pahalilar_sonda(session):
    pazar_ekle(session, adet=40, hasar=HASARSIZ)
    ilan_ekle(session, 1, fiyat=int(sentetik_fiyat(2014, 150000) * 1.2), hasar=HASARSIZ)
    hepsi = _hepsi(session)
    assert len(hepsi) == 41
    assert hepsi[-1]["kaynak_ilan_no"] == "1" and hepsi[-1]["fiyat_kategorisi"] == "cok_pahali"


def test_degisenli_kendi_sinifiyla_kiyaslanir(session):
    pazar_ekle(session, adet=40, hasar=HASARSIZ)
    normal = sentetik_fiyat(2014, 150000)
    for n in range(10):
        ilan_ekle(session, 1 + n, fiyat=int(normal * 0.8), hasar=DEGISENLI)
    ilan_ekle(session, 99, fiyat=int(normal * 0.7), hasar=DEGISENLI)
    hepsi = _hepsi(session)
    birinci = hepsi[0]
    assert birinci["kaynak_ilan_no"] == "99" and birinci["hasar_sinifi"] == "degisenli"
    assert birinci["sinif_sapma_yuzde"] == pytest.approx(-12.5, abs=0.2)
    assert birinci["fiyat_kategorisi"] == "cok_uygun" and birinci["sinif_orneklem"] == 11
    seksen = [i for i in hepsi if i["kaynak_ilan_no"] == "1"][0]
    assert seksen["fiyat_kategorisi"] == "piyasa"


def test_agir_hasar_ve_ilgilenmiyorum_listeye_girmez(session):
    pazar_ekle(session, adet=40, hasar=HASARSIZ)
    ilan_ekle(session, 1, fiyat=100000, hasar={"parcalar": {}, "agir_hasar": True})
    ilan_ekle(session, 2, fiyat=200000, hasar=HASARSIZ, ilgilenmiyorum=True)
    nolar = {i["kaynak_ilan_no"] for i in _hepsi(session)}
    assert "1" not in nolar and "2" not in nolar


def test_kucuk_sinif_karsilastirilmaz(session):
    pazar_ekle(session, adet=40, hasar=HASARSIZ)
    ilan_ekle(session, 1, fiyat=300000, hasar=BOYALI)
    ilan_ekle(session, 2, fiyat=400000, hasar=BOYALI)
    nolar = {i["kaynak_ilan_no"] for i in _hepsi(session)}
    assert "1" not in nolar and "2" not in nolar


def test_az_veri_isareti(session):
    for n in range(40):
        ilan_ekle(session, 1000 + n, yil=2014, km=100000 + n * 2000, fiyat=sentetik_fiyat(2014, 100000 + n * 2000),
                  hasar=HASARSIZ)
    for n in range(3):
        ilan_ekle(session, 1 + n, yil=2014, fiyat=int(sentetik_fiyat(2014, 150000) * (0.85 + n * 0.02)), hasar=BOYALI)
    ilan_ekle(session, 50, yil=2018, fiyat=sentetik_fiyat(2018, 150000), hasar=HASARSIZ)
    hepsi = {i["kaynak_ilan_no"]: i for i in _hepsi(session)}
    assert hepsi["1"]["az_veri"] is True and "boyalı sınıfında yalnız 3 ilan" in hepsi["1"]["az_veri_nedeni"]
    assert hepsi["1000"]["az_veri"] is False and hepsi["1000"]["az_veri_nedeni"] is None
    assert hepsi["50"]["az_veri"] is True and "2018 yılında yalnız 1 ilan" in hepsi["50"]["az_veri_nedeni"]


def test_yetersiz_veri_notu(session):
    for n in range(3):
        ilan_ekle(session, n, fiyat=400000 + n)
    r = rehber.firsatlar(session, "renault", "clio", simdi=SIMDI)
    assert r["ilanlar"] == [] and r["toplam"] == 0 and r["not"]


def test_api_firsatlar(session):
    pazar_ekle(session, adet=40)
    app.dependency_overrides[get_session] = lambda: session
    try:
        c = TestClient(app)
        r = c.get("/api/piyasa/firsatlar", params={"marka_anahtar": "renault", "model_anahtar": "clio"})
        assert r.status_code == 200
        j = r.json()
        assert j["toplam"] == 40 and len(j["ilanlar"]) == 10 and j["not"] is None and j["detay_eksik"] == 0
        assert {"hasar_sinifi", "sinif_sapma_yuzde", "fiyat_kategorisi", "az_veri"} <= set(j["ilanlar"][0])
        assert c.get("/api/piyasa/firsatlar", params={"marka_anahtar": "renault", "model_anahtar": "clio",
                                                      "adet": 0}).status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_detayi_eksik_ilan_siralamaya_ve_sinif_ortalamasina_girmez(session):
    pazar_ekle(session, adet=40)
    oncesi = {i["id"]: i["sinif_sapma_yuzde"] for i in _hepsi(session)}
    eksikler = [ilan_ekle(session, 9000 + n, fiyat=int(sentetik_fiyat(2014, 150000) * 0.6), detay_zamani=None)
                for n in range(3)]
    r = rehber.firsatlar(session, "renault", "clio", simdi=SIMDI)
    assert r["toplam"] == 40 and r["detay_eksik"] == 3
    hepsi = _hepsi(session)
    assert not {e.id for e in eksikler} & {i["id"] for i in hepsi}
    sonrasi = {i["id"]: i["sinif_sapma_yuzde"] for i in hepsi}
    # sınıf ortancası eksik ilanlardan etkilenmez (yalnız eğitim verisi değiştiği için küçük kayma olabilir)
    assert max(abs(sonrasi[k] - oncesi[k]) for k in oncesi) < 3
