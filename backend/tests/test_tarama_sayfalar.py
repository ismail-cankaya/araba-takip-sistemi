from pathlib import Path
from urllib.parse import parse_qs, urlparse

from app.tarama.sayfalar import aciklama_bul, sayfa_turu, sayfa_url

ORNEK = Path(__file__).parent / "ornekler_tarama"


def oku(ad):
    return (ORNEK / ad).read_text(encoding="utf-8")


def qs(url):
    return parse_qs(urlparse(url).query)


def test_sahibinden_giris_tanir():
    url = "https://secure.sahibinden.com/giris?return_url=https%3A%2F%2Fwww.sahibinden.com%2Fotomobil"
    assert sayfa_turu("sahibinden", url, "sahibinden.com Giriş", "Giriş yap", "<html></html>") == "giris"
    assert sayfa_turu("sahibinden", "https://www.sahibinden.com/otomobil", "",
                      "sahibinden.com'a giriş yapmanız gerekmektedir.", "<html></html>") == "giris"


def test_arabam_dogrulama_tanir():
    assert sayfa_turu("arabam", "https://www.arabam.com/ikinci-el/otomobil", "Bir dakika lütfen...", "",
                      "<html></html>") == "dogrulama"
    assert sayfa_turu("sahibinden", "https://www.sahibinden.com/cs/tloading", "", "", "<html></html>") == "dogrulama"
    assert sayfa_turu("sahibinden", "https://www.sahibinden.com/otomobil", "",
                      "Tarayıcınızı kontrol ediyoruz", "<html></html>") == "dogrulama"


def test_sahibinden_basili_tut_dogrulamasi_tanir():
    # 12 Aralık 2026: 2. sonuç sayfasında çıkan "Basılı Tut" ekranı (gerçek sayfadan kısaltıldı)
    url = "https://www.sahibinden.com/otomobil/benzin-lpg?price_max=500000&pagingOffset=20"
    html = ("<html><head><title>Access to this page has been denied</title>"
            "<script>window._pxAppId = 'PXQerrWGjI';</script></head><body>"
            "<div class='px-captcha-container'><div id='px-captcha'></div></div></body></html>")
    metin = ("Bağlantınız kontrol ediliyor...\nDevam edebilmek için lütfen aşağıdaki butona basılı tutun.\n"
             "Referans Kimliği 060bba80")
    assert sayfa_turu("sahibinden", url, "Access to this page has been denied", metin, html) == "dogrulama"
    # metin henüz yüklenmemiş olsa da işaretlemeden tanınır
    assert sayfa_turu("sahibinden", url, "", "", html) == "dogrulama"


def test_arabam_liste_ve_detay():
    html = '<script>window.model = {"Total": 3, "Documents": []};</script>'
    assert sayfa_turu("arabam", "https://www.arabam.com/ikinci-el/otomobil?fuel=LPG", "LPG", "", html) == "liste"
    url = "https://www.arabam.com/ilan/galeriden-satilik-renault-clio/temiz/46172449"
    assert sayfa_turu("arabam", url, "Galeriden Renault", "", oku("arabam_detay.html")) == "detay"


def test_sahibinden_liste_ve_detay():
    assert sayfa_turu("sahibinden", "https://www.sahibinden.com/otomobil", "Otomobil", "",
                      '<table id="searchResultsTable"></table>') == "liste"
    assert sayfa_turu("sahibinden", "https://www.sahibinden.com/ilan/vasita-otomobil-renault-1234567890/detay",
                      "", "", oku("sahibinden_detay.html")) == "detay"


def test_bilinmiyor():
    assert sayfa_turu("arabam", "https://www.arabam.com/", "arabam.com", "", "<html></html>") == "bilinmiyor"


def test_sayfa_url_arabam():
    taban = "https://www.arabam.com/ikinci-el/otomobil?fuel=LPG&take=50"
    u = sayfa_url("arabam", taban, 3)
    assert qs(u) == {"fuel": ["LPG"], "take": ["50"], "page": ["3"]}
    assert urlparse(u).path == "/ikinci-el/otomobil"
    assert "page" not in qs(sayfa_url("arabam", taban + "&page=4", 1))


def test_sayfa_url_sahibinden():
    u = sayfa_url("sahibinden", "https://www.sahibinden.com/otomobil?pagingSize=50&price_max=500000", 3)
    assert qs(u) == {"pagingSize": ["50"], "price_max": ["500000"], "pagingOffset": ["100"]}
    assert qs(sayfa_url("sahibinden", "https://www.sahibinden.com/otomobil?a=1", 2)) == {
        "a": ["1"], "pagingOffset": ["20"]}
    assert "pagingOffset" not in qs(sayfa_url("sahibinden", "https://www.sahibinden.com/otomobil?pagingOffset=40", 1))


def test_aciklama_bul_arabam():
    m = aciklama_bul("arabam", oku("arabam_detay.html"))
    assert m.startswith("ARAÇ TEMİZ BAKIMLI")
    assert "TAKAS OLUR" in m
    assert "  " not in m and "\n\n\n" not in m  # satır sonları korunur, fazlası sadeleşir
    assert all(s == s.strip() for s in m.split("\n"))


def test_aciklama_bul_sahibinden():
    assert aciklama_bul("sahibinden", oku("sahibinden_detay.html")).startswith("Araç sorunsuzdur")


def test_aciklama_bul_kisa_none():
    assert aciklama_bul("arabam", '<div id="tab-description">Açıklama kısa</div>') is None
    assert aciklama_bul("arabam", "<html></html>") is None


def test_aciklama_bul_uzun_kesilir():
    html = f'<div id="tab-description">{"a" * 25000}</div>'
    assert len(aciklama_bul("arabam", html)) == 20000


def test_arabam_liste_gercek_yapi():
    # 9 Aralık 2026'da görülen yapı: veri `<script id="model-data">` içinde `var model = {...}`
    html = ('<script id="model-data" data-recompile="true" type="text/javascript">\n'
            '    var model = {"BreadCrumb":[],"Total":852,"TotalPages":18,"Documents":[{"Id":1}]};</script>')
    assert sayfa_turu("arabam", "https://www.arabam.com/ikinci-el/otomobil?fuel=LPG", "LPG", "", html) == "liste"
