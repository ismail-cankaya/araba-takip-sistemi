from datetime import date

from app.normalize import anahtar, km_coz, satici_coz, tarih_coz, tl_coz, vites_coz, yakit_coz


def test_anahtar_turkce():
    assert anahtar("Şahin S") == "sahin-s"
    assert anahtar("İstanbul Avrupa") == "istanbul-avrupa"
    assert anahtar("  Çağrı -- Ünlü  ") == "cagri-unlu"
    assert anahtar("1.3 Multijet") == "1-3-multijet"


def test_tl_coz():
    assert tl_coz("184.000 TL") == 184000
    assert tl_coz("1.250.000 TL") == 1250000
    assert tl_coz("12.500 EUR") is None
    assert tl_coz("") is None
    assert tl_coz(None) is None


def test_km_coz():
    assert km_coz("123.000 KM") == 123000
    assert km_coz("168.000") == 168000
    assert km_coz("") is None


def test_yakit_coz():
    assert yakit_coz("LPG & benzin") == "benzin_lpg"
    assert yakit_coz("Benzin & LPG") == "benzin_lpg"
    assert yakit_coz("LPG") == "benzin_lpg"
    assert yakit_coz("Dizel") == "dizel"
    assert yakit_coz("Benzin") == "benzin"
    assert yakit_coz(None) is None


def test_vites_ve_satici_coz():
    assert vites_coz("Düz") == "duz"
    assert vites_coz("Manuel") == "duz"
    assert vites_coz("Yarı Otomatik") == "yari_otomatik"
    assert vites_coz("Otomatik") == "otomatik"
    assert satici_coz("Galeriden") == "galeri"
    assert satici_coz("Sahibinden") == "sahibinden"
    assert satici_coz("Yetkili Bayiden") == "yetkili_bayi"


def test_tarih_coz():
    assert tarih_coz("08 Aralık 2026") == date(2026, 12, 8)
    assert tarih_coz("1 Ocak 2027") == date(2027, 1, 1)
    assert tarih_coz("dün") is None
