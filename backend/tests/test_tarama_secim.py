from datetime import timedelta

from app.kayit import YakalamaSonucu
from app.models import Degerleme, FiyatGoruntusu, IlanDetayi, Yakalama
from app.tarama.secim import detay_adaylari
from tests.yardimci import SIMDI, ilan_ekle

VARSAYILAN = ["yeni", "fiyat_degisen", "analizsiz"]


def sonuc(yeniler=(), dusenler=()):
    return YakalamaSonucu(yakalama=Yakalama(zaman=SIMDI, durum="tamam"), yeni_ilanlar=list(yeniler),
                          dusenler=list(dusenler))


def detay(session, ilan, durum="tamam"):
    session.add(IlanDetayi(ilan_id=ilan.id, metin_ozeti="x", alanlar={}, kaynak="kural", durum=durum, zaman=SIMDI))
    session.flush()


def deger(session, ilan, sapma):
    session.add(Degerleme(ilan_id=ilan.id, adil_deger=1, alt=1, ust=1, sapma_yuzde=sapma, orneklem=30, zaman=SIMDI))
    session.flush()


def test_yeni_ve_analizsiz_birlesir_tekrarsiz(session):
    a = ilan_ekle(session, 1, fiyat=100)
    b = ilan_ekle(session, 2, fiyat=100, ilk=SIMDI - timedelta(days=3))
    secilen = detay_adaylari(session, sonuc([a]), [a.id, b.id], VARSAYILAN, 10)
    assert sorted(i.id for i in secilen) == sorted([a.id, b.id])


def test_ilgilenmiyorum_ve_satildi_haric(session):
    a = ilan_ekle(session, 1, fiyat=100, ilgilenmiyorum=True)
    b = ilan_ekle(session, 2, fiyat=100, satildi=True)
    assert detay_adaylari(session, sonuc([a, b]), [a.id, b.id], VARSAYILAN, 10) == []


def test_analizli_ilan_secilmez(session):
    a = ilan_ekle(session, 1, fiyat=100, ilk=SIMDI - timedelta(days=3))
    b = ilan_ekle(session, 2, fiyat=100, ilk=SIMDI - timedelta(days=3))
    detay(session, a, "tamam")
    detay(session, b, "hata")
    assert [i.id for i in detay_adaylari(session, sonuc(), [a.id, b.id], ["analizsiz"], 10)] == [b.id]


def test_fiyat_degisen_secilir(session):
    eski = SIMDI - timedelta(days=3)
    a = ilan_ekle(session, 1, fiyat=90, ilk=eski, fiyatlar=[(eski, 100), (SIMDI, 90)])
    b = ilan_ekle(session, 2, fiyat=100, ilk=eski)
    detay(session, a)
    detay(session, b)
    assert [i.id for i in detay_adaylari(session, sonuc(), [a.id, b.id], ["fiyat_degisen"], 10)] == [a.id]


def test_hepsi(session):
    a = ilan_ekle(session, 1, fiyat=100, ilk=SIMDI - timedelta(days=3))
    detay(session, a)
    assert [i.id for i in detay_adaylari(session, sonuc(), [a.id], ["hepsi"], 10)] == [a.id]


def test_siralama_sapmaya_gore(session):
    a = ilan_ekle(session, 1, fiyat=100)
    b = ilan_ekle(session, 2, fiyat=100)
    c = ilan_ekle(session, 3, fiyat=100)
    deger(session, a, -3)
    deger(session, c, -15)
    secilen = detay_adaylari(session, sonuc([a, b, c]), [a.id, b.id, c.id], VARSAYILAN, 10)
    assert [i.id for i in secilen] == [c.id, a.id, b.id]


def test_azami_sinir(session):
    ilanlar = [ilan_ekle(session, n, fiyat=100) for n in range(5)]
    assert len(detay_adaylari(session, sonuc(ilanlar), [i.id for i in ilanlar], VARSAYILAN, 2)) == 2
    assert detay_adaylari(session, sonuc(ilanlar), [i.id for i in ilanlar], VARSAYILAN, 0) == []
