from pathlib import Path

import pytest

from app import hasar

KLASOR = Path(__file__).parent / "ornekler_tarama"


def ORNEK(ad: str) -> str:
    return (KLASOR / ad).read_text(encoding="utf-8")


@pytest.mark.parametrize("ad,beklenen", [
    ("Motor Kaputu", "kaput"), ("kaput", "kaput"), ("ön kaput", "kaput"),
    ("arka kaput", "bagaj"), ("bagaj kapağı", "bagaj"), ("Bagaj", "bagaj"),
    ("sağ ön çam", "sag_on_camurluk"), ("Sol Arka Çamurluk", "sol_arka_camurluk"),
    ("SAĞ ÖN KAPI", "sag_on_kapi"), ("ön tampon", "on_tampon"), ("tavan", "tavan"),
    ("sağ çamurluk", None), ("ön kapılar", None), ("lastikler", None), ("direkler", None),
])
def test_parca_anahtari(ad, beklenen):
    assert hasar.parca_anahtari(ad) == beklenen


def test_parcalar_sabit_sirada():
    assert hasar.PARCALAR == ["on_tampon", "kaput", "tavan", "bagaj", "arka_tampon", "sol_on_camurluk",
                              "sol_on_kapi", "sol_arka_kapi", "sol_arka_camurluk", "sag_on_camurluk",
                              "sag_on_kapi", "sag_arka_kapi", "sag_arka_camurluk"]
    assert set(hasar.PARCA_ADLARI) == set(hasar.PARCALAR)


def test_arabam_hasar():
    s = hasar.arabam_hasar(ORNEK("arabam_hasar.html"))
    assert s["parcalar"]["kaput"] == "degisen" and s["parcalar"]["sag_on_camurluk"] == "degisen"
    assert s["parcalar"]["bagaj"] == "boyali" and s["parcalar"]["sol_on_kapi"] == "boyali"
    assert "tavan" not in s["parcalar"]  # notset
    assert len(s["parcalar"]) == 7
    assert s["tramer"] is None and s["agir_hasar"] is None and s["diger"] == []


def test_arabam_tramer_tutari():
    html = ORNEK("arabam_hasar.html").replace("Tramer tutarı belirtilmemiş", "Tramer tutarı: 12.500 TL")
    assert hasar.arabam_hasar(html)["tramer"] == 12500


def test_arabam_lokal_boya():
    html = ORNEK("arabam_hasar.html").replace(
        '"Name":"Tavan","Value":"0","ImagePath":null,"Order":5,"ValueDescription":"Belirtilmemiş","ValueText":"notset"',
        '"Name":"Tavan","Value":"4","ImagePath":null,"Order":5,"ValueDescription":"Lokal Boyalı","ValueText":"localpainted"')
    assert hasar.arabam_hasar(html)["parcalar"]["tavan"] == "lokal"


def test_arabam_hasar_yok_ya_da_bozuk():
    assert hasar.arabam_hasar("<html></html>") is None
    assert hasar.arabam_hasar('<div id="tab-damage-information"><script>window.damage = [bozuk</script></div>') is None


def test_sahibinden_hasar():
    s = hasar.sahibinden_hasar(ORNEK("sahibinden_hasar.html"))
    assert s["parcalar"]["sag_on_kapi"] == "degisen" and s["parcalar"]["kaput"] == "boyali"
    assert s["parcalar"]["sol_arka_kapi"] == "lokal" and s["parcalar"]["tavan"] == "orijinal"
    assert len(s["parcalar"]) == 13 and s["diger"] == ["Tavan (Dolu Eziği)"] and s["agir_hasar"] is False
    assert s["tramer"] is None


def test_sahibinden_agir_hasar_evet():
    html = ORNEK("sahibinden_hasar.html").replace("<span>Hayır</span>", "<span>Evet</span>")
    assert hasar.sahibinden_hasar(html)["agir_hasar"] is True


def test_sahibinden_bolum_yok():
    assert hasar.sahibinden_hasar("<html><body>yok</body></html>") is None


def test_hasar_bul_site_secer():
    assert hasar.hasar_bul("arabam", ORNEK("sahibinden_hasar.html")) is None
    assert hasar.hasar_bul("sahibinden", ORNEK("sahibinden_hasar.html")) is not None
    assert hasar.hasar_bul("arabam", ORNEK("arabam_hasar.html")) is not None
    assert hasar.hasar_bul("baska", "<html></html>") is None
