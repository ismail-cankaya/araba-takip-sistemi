import pytest

from app.kaynaklar import sahibinden
from app.kaynaklar.ortak import YapiDegisti
from tests.ornekler import REKLAM_SATIRI, sahibinden_satir, sahibinden_tablo

URL = "https://www.sahibinden.com/otomobil-benzin-lpg?a5_max=220000"


def test_satirlar_okunur():
    html = sahibinden_tablo([sahibinden_satir(1111), sahibinden_satir(2222, fiyat="1.250.000 TL")])
    sonuc = sahibinden.ayristir({"html": html, "sayfa_url": URL})
    assert [i.kaynak_ilan_no for i in sonuc.ilanlar] == ["1111", "2222"]
    i = sonuc.ilanlar[0]
    assert i.kaynak == "sahibinden"
    assert i.url == "https://www.sahibinden.com/ilan/vasita-otomobil-renault-ornek-1111/detay"
    assert (i.marka, i.model, i.seri) == ("Renault", "Clio", "1.2 Joy")
    assert i.model_adi == "Renault Clio 1.2 Joy"
    assert (i.yil, i.km, i.fiyat, i.renk) == (2014, 168000, 455000, "Beyaz")
    assert (i.il, i.ilce) == ("Ankara", "Çankaya")
    assert i.resim_url == "https://i0.shbdn.com/photos/x/thmb_1111.jpg"
    assert sonuc.ilanlar[1].fiyat == 1250000


def test_baslik_saklanmaz():
    sonuc = sahibinden.ayristir({"html": sahibinden_tablo([sahibinden_satir(1)]), "sayfa_url": URL})
    assert "AHMET" not in repr(sonuc.ilanlar[0])


def test_reklam_satiri_atlanir():
    html = sahibinden_tablo([REKLAM_SATIRI, sahibinden_satir(3333)])
    sonuc = sahibinden.ayristir({"html": html, "sayfa_url": URL})
    assert [i.kaynak_ilan_no for i in sonuc.ilanlar] == ["3333"]
    assert sonuc.eksik_alanli == 0


def test_tablo_yok_yapi_degisti():
    html = "<html><body>Tarayıcınızı kontrol ediyoruz... Devam Et</body></html>"
    with pytest.raises(YapiDegisti):
        sahibinden.ayristir({"html": html, "sayfa_url": URL})


def test_basliksiz_sinif_yedegi():
    html = sahibinden_tablo([sahibinden_satir(4444, km="99.000")], baslik=False)
    [i] = sahibinden.ayristir({"html": html, "sayfa_url": URL}).ilanlar
    assert (i.marka, i.model, i.seri, i.yil, i.km, i.renk) == ("Renault", "Clio", "1.2 Joy", 2014, 99000, "Beyaz")


def test_tl_olmayan_atlanir():
    html = sahibinden_tablo([sahibinden_satir(5555, fiyat="12.000 EUR")])
    sonuc = sahibinden.ayristir({"html": html, "sayfa_url": URL})
    assert sonuc.ilanlar == [] and sonuc.atlanan == 1


def test_toplam_metni():
    sonuc = sahibinden.ayristir(
        {"html": sahibinden_tablo([sahibinden_satir(1)]), "sayfa_url": URL, "toplam_metni": "Aramanızda 3.412 ilan bulundu."}
    )
    assert sonuc.site_toplam == 3412
