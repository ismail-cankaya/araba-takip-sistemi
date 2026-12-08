from datetime import timedelta

from sqlalchemy import select

from app import degerleme
from app.models import Degerleme
from tests.yardimci import SIMDI, ilan_ekle, pazar_ekle, sentetik_fiyat


def deger(session, ilan):
    return session.get(Degerleme, ilan.id)


def test_dogru_trend_ve_ucuz_ilan(session):
    pazar_ekle(session, 40)
    ucuz = ilan_ekle(session, 1, yil=2015, km=120000, fiyat=int(sentetik_fiyat(2015, 120000) * 0.75))
    adil = ilan_ekle(session, 2, yil=2012, km=200000, fiyat=sentetik_fiyat(2012, 200000))
    assert degerleme.degerle(session, simdi=SIMDI) == 42
    d = deger(session, ucuz)
    assert -30 <= d.sapma_yuzde <= -20
    assert d.alt < d.adil_deger < d.ust
    assert d.orneklem >= 40
    assert abs(deger(session, adil).sapma_yuzde) < 5


def test_az_ornekte_tahmin_yok(session):
    pazar_ekle(session, 29)
    assert degerleme.degerle(session, simdi=SIMDI) == 0
    assert degerleme.grup_ornek_sayisi(session, "renault", "clio", simdi=SIMDI) == 29


def test_aykiri_deger_modeli_bozmaz(session):
    pazar_ekle(session, 40)
    kapora = ilan_ekle(session, 1, yil=2016, km=90000, fiyat=50000)  # kapora / hatalı ilan
    normal = ilan_ekle(session, 2, yil=2016, km=90000, fiyat=sentetik_fiyat(2016, 90000))
    degerleme.degerle(session, simdi=SIMDI)
    assert deger(session, kapora).sapma_yuzde < -80
    assert abs(deger(session, normal).sapma_yuzde) < 5


def test_tekil_matris_cokmez(session):
    for n in range(35):
        ilan_ekle(session, n, yil=2014, km=150000, fiyat=500000 + n * 1000)
    assert degerleme.degerle(session, simdi=SIMDI) == 35
    assert all(abs(d.sapma_yuzde) < 5 for d in session.scalars(select(Degerleme)))


def test_eski_ilanlar_disarida(session):
    pazar_ekle(session, 35, gorulme=SIMDI - timedelta(days=61))
    pazar_ekle(session, 10, baslangic_no=5000, tohum=2)
    assert degerleme.degerle(session, simdi=SIMDI) == 0


def test_grup_disi_degerlemeler_silinir(session):
    ilanlar = pazar_ekle(session, 30)
    degerleme.degerle(session, simdi=SIMDI)
    session.delete(ilanlar[0])
    session.flush()
    degerleme.degerle(session, {("renault", "clio")}, simdi=SIMDI)
    assert session.scalar(select(Degerleme).limit(1)) is None


def test_eksik_alanli_ilan_disarida(session):
    pazar_ekle(session, 30)
    bos = ilan_ekle(session, 1, yil=None, km=150000, fiyat=500000)
    assert degerleme.degerle(session, simdi=SIMDI) == 30
    assert deger(session, bos) is None
