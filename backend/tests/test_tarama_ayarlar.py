import pytest
from pydantic import ValidationError

from app.tarama.ayarlar import (
    AramaOzelAyarlari,
    AramaTaramaAyarlari,
    GenelTaramaAyarlari,
    ProgramSatiri,
    etkin_ayarlar,
    genel_oku,
    genel_yaz,
    oturum_oku,
    oturum_yaz,
)
from app.models import Arama
from tests.test_api import TEST_ARAMASI, istemci  # noqa: F401


def test_program_satiri_gecersiz_saat():
    with pytest.raises(ValidationError):
        ProgramSatiri(gunler=[0], saat="25:00", mod="hizli", siteler=["arabam"])


def test_program_satiri_bos_site_ve_gun():
    with pytest.raises(ValidationError):
        ProgramSatiri(gunler=[0], saat="09:00", mod="hizli", siteler=[])
    with pytest.raises(ValidationError):
        ProgramSatiri(gunler=[], saat="09:00", mod="hizli", siteler=["arabam"])
    with pytest.raises(ValidationError):
        ProgramSatiri(gunler=[7], saat="09:00", mod="hizli", siteler=["arabam"])


def test_program_satiri_gunler_siralanir():
    s = ProgramSatiri(gunler=[4, 0, 4], saat="09:00", mod="detayli", siteler=["arabam", "sahibinden"])
    assert s.gunler == [0, 4]


def test_arama_ayarlari_varsayilan():
    a = AramaTaramaAyarlari()
    assert a.azami_sayfa == 3
    assert a.azami_detay == 150  # 3 sayfa × 50 ilan
    assert a.detay_secimi == ["yeni", "fiyat_degisen", "analizsiz"]
    assert a.erken_dur is True


def test_genel_bekleme_min_maks():
    with pytest.raises(ValidationError):
        GenelTaramaAyarlari(sayfa_bekleme=(40, 20))


def test_genel_ayarlar_kaydedilir(session):
    assert genel_oku(session) == GenelTaramaAyarlari()
    genel_yaz(session, GenelTaramaAyarlari(gunluk_sayfa=10))
    assert genel_oku(session).gunluk_sayfa == 10


def test_oturum_yaz_birlestirir(session):
    oturum_yaz(session, "sahibinden", son_deneme="x")
    oturum_yaz(session, "sahibinden", basarisiz=True)
    o = oturum_oku(session, "sahibinden")
    assert o["son_deneme"] == "x"
    assert o["basarisiz"] is True


def test_arama_programi_kaydedilir(istemci):
    girdi = {**TEST_ARAMASI, "otomatik": True,
             "program": [{"gunler": [0, 2], "saat": "09:00", "mod": "detayli", "siteler": ["arabam"]}],
             "tarama_ayarlari": {"azami_sayfa": 2}}
    r = istemci.post("/api/aramalar", json=girdi)
    assert r.status_code == 201, r.text
    a = istemci.get(f"/api/aramalar/{r.json()['id']}").json()
    assert a["otomatik"] is True
    assert a["program"] == [{"gunler": [0, 2], "saat": "09:00", "mod": "detayli", "siteler": ["arabam"]}]
    assert a["tarama_ayarlari"]["azami_sayfa"] == 2
    assert a["tarama_ayarlari"]["azami_detay"] == 100  # verilmezse sayfa × 50


def test_ozel_ayar_yoksa_genel_gecerli(session):
    genel_yaz(session, GenelTaramaAyarlari(gunluk_sayfa=10))
    a = Arama(ad="x", tarama_ayarlari={})
    assert etkin_ayarlar(session, a) == genel_oku(session)
    assert etkin_ayarlar(session, None).gunluk_sayfa == 10


def test_ozel_ayar_yalniz_verilen_alanlari_ezer(session):
    genel_yaz(session, GenelTaramaAyarlari(gunluk_sayfa=10, en_az_aralik_saat=5))
    a = Arama(ad="x", tarama_ayarlari={"ozel": {"en_az_aralik_saat": 1, "sayfa_bekleme": [5, 6],
                                                "siteler": {"sahibinden": False}}})
    e = etkin_ayarlar(session, a)
    assert (e.gunluk_sayfa, e.en_az_aralik_saat, e.sayfa_bekleme) == (10, 1, (5, 6))
    assert e.siteler == {"arabam": True, "sahibinden": False}


def test_ozel_ayar_dogrulama():
    with pytest.raises(ValidationError):
        AramaOzelAyarlari(sayfa_bekleme=(9, 3))
    with pytest.raises(ValidationError):
        AramaOzelAyarlari(sessiz_baslangic="01:00")
    with pytest.raises(ValidationError):
        AramaOzelAyarlari(siteler={"baska": True})
    assert AramaOzelAyarlari(sessiz_baslangic="01:00", sessiz_bitis="01:00").sessiz_bitis == "01:00"


def test_azami_detay_sayfa_carpi_ilan():
    assert AramaTaramaAyarlari(azami_sayfa=5).azami_detay == 250
    assert AramaTaramaAyarlari(azami_sayfa=3, azami_detay=30).azami_detay == 30  # elle düşürülebilir
    assert AramaTaramaAyarlari(azami_sayfa=3, azami_detay=500).azami_detay == 150  # sayfa × 50'yi aşamaz
    assert AramaTaramaAyarlari(azami_sayfa=20, azami_detay=1000).azami_detay == 1000
    assert AramaTaramaAyarlari.model_validate({"azami_sayfa": 2, "azami_detay": None}).azami_detay == 100
