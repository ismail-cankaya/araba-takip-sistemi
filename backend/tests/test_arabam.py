from dataclasses import asdict
from datetime import date

import pytest

from app.filtreler import AramaFiltreleri
from app.kaynaklar import arabam
from app.kaynaklar.ortak import YapiDegisti
from tests.ornekler import arabam_dokuman, arabam_sayfa


def test_ayristir_alanlar():
    sonuc = arabam.ayristir(arabam_sayfa([arabam_dokuman()], toplam=8186))
    assert sonuc.site_toplam == 8186
    assert sonuc.sayfa_no == 1
    [i] = sonuc.ilanlar
    assert i.kaynak == "arabam"
    assert i.kaynak_ilan_no == "46155307"
    assert i.url.startswith("https://www.arabam.com/ilan/")
    assert i.model_adi == "Fiat Egea 1.3 Multijet Easy"
    assert (i.marka, i.model, i.seri) == ("Fiat", "Egea", "1.3 Multijet Easy")
    assert (i.yil, i.km, i.fiyat) == (2022, 123000, 760000)
    assert (i.yakit, i.vites, i.satici_tipi) == ("dizel", "duz", "galeri")
    assert (i.renk, i.il, i.ilce) == ("Beyaz", "Mersin", "Mezitli")
    assert i.resim_url.endswith("_240x180.jpg")
    assert i.ilan_tarihi == date(2026, 12, 8)


def test_baslik_ve_firma_saklanmaz():
    [i] = arabam.ayristir(arabam_sayfa([arabam_dokuman()])).ilanlar
    degerler = " ".join(str(v) for v in asdict(i).values())
    assert "ORNEK GALERI" not in degerler
    assert "TRAMERSİZ" not in degerler
    assert "12511329" not in degerler


def test_yedek_alanlar_light_detail():
    d = arabam_dokuman(DetailedProperties=None, PropertyListWithKey=None)
    [i] = arabam.ayristir(arabam_sayfa([d])).ilanlar
    assert (i.yakit, i.vites, i.satici_tipi, i.renk) == ("dizel", "duz", "galeri", "Beyaz")


def test_tl_olmayan_fiyat_atlanir():
    sonuc = arabam.ayristir(arabam_sayfa([arabam_dokuman(FormattedPrice="12.500 EUR")]))
    assert sonuc.atlanan == 1
    assert sonuc.ilanlar == []
    assert sonuc.eksik_alanli == 0


def test_eksik_alan_sayilir():
    sonuc = arabam.ayristir(arabam_sayfa([arabam_dokuman(Km=None)]))
    assert sonuc.eksik_alanli == 1
    assert sonuc.ilanlar == []


def test_documents_yoksa_yapi_degisti():
    with pytest.raises(YapiDegisti):
        arabam.ayristir({"Total": 5})


TEST_ARAMASI = AramaFiltreleri(
    yakitlar=["benzin_lpg"], yil_min=2008, fiyat_max=500000, km_max=220000
)


def test_link_test_aramasi():
    assert arabam.link_uret(TEST_ARAMASI) == [
        "https://www.arabam.com/ikinci-el/otomobil?minYear=2008&maxkm=220000&maxPrice=500000"
        "&fuel=LPG&sort=startedAt.desc&take=50"
    ]


def test_link_model_basina():
    f = AramaFiltreleri(modeller=["fiat/egea", "renault/clio"], vitesler=["duz", "yari_otomatik"])
    linkler = arabam.link_uret(f)
    assert linkler == [
        "https://www.arabam.com/ikinci-el/otomobil/fiat-egea?gear=D%C3%BCz&gear=Yar%C4%B1+Otomatik"
        "&sort=startedAt.desc&take=50",
        "https://www.arabam.com/ikinci-el/otomobil/renault-clio?gear=D%C3%BCz&gear=Yar%C4%B1+Otomatik"
        "&sort=startedAt.desc&take=50",
    ]


def test_link_marka_basina_agac_yolu_ile():
    f = AramaFiltreleri(markalar=["alfa-romeo"])
    assert arabam.link_uret(f, {"alfa-romeo": "otomobil/alfa-romeo"}) == [
        "https://www.arabam.com/ikinci-el/otomobil/alfa-romeo?sort=startedAt.desc&take=50"
    ]


def test_yerel_filtreler():
    assert arabam.yerel_filtreler(AramaFiltreleri(iller=["ankara"])) == ["iller"]
    assert arabam.yerel_filtreler(TEST_ARAMASI) == []


def test_markalari_ozetle():
    facets = [{"Items": [{"SubCategories": [
        {"Name": "Alfa Romeo", "IsBrand": True, "AbsoluteUrl": "otomobil/alfa-romeo"},
        {"Name": "Fiat", "IsBrand": True, "AbsoluteUrl": "otomobil/fiat"},
        {"Name": "Diğer", "IsBrand": False, "AbsoluteUrl": "otomobil/diger"},
    ]}]}]
    assert arabam.markalari_ozetle(facets) == {"markalar": [
        {"ad": "Alfa Romeo", "anahtar": "alfa-romeo", "yol": "otomobil/alfa-romeo"},
        {"ad": "Fiat", "anahtar": "fiat", "yol": "otomobil/fiat"},
    ]}
