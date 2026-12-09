from datetime import timedelta

from sqlalchemy import func, select

from app import arac
from app.models import Arac, AracAyrimi
from tests.yardimci import SIMDI, ilan_ekle

ESKI = SIMDI - timedelta(days=20)


def eski_ilan(session, no=1, **k):
    v = dict(fiyat=500000, km=98000, renk="Beyaz", ilk=ESKI - timedelta(days=30), gorulme=ESKI)
    v.update(k)
    return ilan_ekle(session, no, **v)


def yeni_ilan(session, no=2, **k):
    v = dict(fiyat=480000, km=98500, renk="beyaz", ilk=SIMDI, gorulme=SIMDI)
    v.update(k)
    return ilan_ekle(session, no, **v)


def test_yeniden_yayin_kesin_eslesir(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    assert arac.eslestir(session, y) == e
    assert y.arac_id is not None and y.arac_id == e.arac_id
    assert session.scalar(select(func.count(Arac.id))) == 1


def test_diger_sitede_eslesir_ve_gruba_katilir(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    s = yeni_ilan(session, 3, kaynak="sahibinden", km=98000)
    assert arac.eslestir(session, s) in (e, y)
    assert s.arac_id == e.arac_id
    assert {i.id for i in arac.kardesler(session, e)} == {y.id, s.id}


def test_kesin_olmayanlar_eslesmez(session):
    e = eski_ilan(session)
    farkli = [
        yeni_ilan(session, 10, km=100500),          # km farkı > 1000
        yeni_ilan(session, 11, renk="Siyah"),        # renk çelişiyor
        yeni_ilan(session, 12, yil=2015),            # yıl farklı
        yeni_ilan(session, 13, vites="otomatik"),    # vites farklı
        yeni_ilan(session, 14, il="İzmir"),          # il farklı
        yeni_ilan(session, 15, ilk=ESKI + timedelta(days=61), gorulme=ESKI + timedelta(days=61)),  # 61 gün ara
    ]
    for i in farkli:
        assert arac.eslestir(session, i) is None, i.kaynak_ilan_no
    assert e.arac_id is None


def test_dusuk_km_eslesmez(session):
    eski_ilan(session, km=10)
    assert arac.eslestir(session, yeni_ilan(session, km=10)) is None


def test_iki_farkli_araca_uyan_birlestirilmez(session):
    eski_ilan(session, 1)
    eski_ilan(session, 2, km=98400)
    assert arac.eslestir(session, yeni_ilan(session, 3, km=98200)) is None


def test_bilinmeyen_renk_engel_degil(session):
    e = eski_ilan(session, renk=None)
    assert arac.eslestir(session, yeni_ilan(session)) == e


def test_ayir_ve_tekrar_birlesmez(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    arac.ayir(session, y)
    assert y.arac_id is None and e.arac_id is None
    assert session.scalar(select(func.count(Arac.id))) == 0
    assert session.scalar(select(func.count()).select_from(AracAyrimi)) == 1
    assert arac.eslestir(session, y) is None


def test_ayir_uclu_grup(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    s = yeni_ilan(session, 3, kaynak="sahibinden")
    arac.birlestir(session, e, y)
    arac.birlestir(session, e, s)
    arac.ayir(session, s)
    assert s.arac_id is None and e.arac_id == y.arac_id is not None


def test_elle_birlestir_ayrimi_kaldirir(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    arac.ayir(session, y)
    arac.birlestir(session, e, y)
    assert e.arac_id == y.arac_id is not None
    assert session.scalar(select(func.count()).select_from(AracAyrimi)) == 0


def test_olasi_eslesmeler(session):
    e = eski_ilan(session)
    yakin = yeni_ilan(session, 2, km=101000)    # kesin değil ama olası
    ilan_ekle(session, 3, fiyat=1, km=150000)   # çok uzak
    ilan_ekle(session, 4, fiyat=1, km=98000, renk="Kırmızı")  # renk çelişiyor
    assert [i.id for i in arac.olasi(session, e)] == [yakin.id]


def test_gecmis_birlesik(session):
    e = eski_ilan(session, fiyatlar=[(ESKI - timedelta(days=30), 520000), (ESKI, 500000)])
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    g = arac.gecmis(session, y)
    assert g.ilk_gorulme == e.ilk_gorulme
    assert [f.fiyat for f in g.fiyatlar] == [520000, 500000, 480000]
    assert [f.ilan_id for f in g.fiyatlar] == [e.id, e.id, y.id]


def test_gecmis_tek_ilan(session):
    y = yeni_ilan(session)
    g = arac.gecmis(session, y)
    assert g.ilk_gorulme == y.ilk_gorulme and [f.fiyat for f in g.fiyatlar] == [480000]


def test_tekil(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    t = ilan_ekle(session, 9, fiyat=1, km=50000)
    arac.eslestir(session, y)
    assert {i.id for i in arac.tekil([e, y, t])} == {y.id, t.id}


def test_hepsini_eslestir(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    assert arac.hepsini_eslestir(session) == 1
    assert e.arac_id == y.arac_id is not None
