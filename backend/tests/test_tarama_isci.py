import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import select

from app import aciklama, bildirim, kayit
from app.models import Arama, Ilan, IlanDetayi, TaramaIsi, Yakalama
from app.tarama import isci
from app.tarama.ayarlar import GenelTaramaAyarlari, genel_yaz, oturum_oku, oturum_yaz
from app.tarama.isci import Ortam, SayfaBilgisi
from tests.ornekler import arabam_lpg, sahibinden_satir, sahibinden_tablo

SIMDI = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
LISTE_URL = "https://www.arabam.com/ikinci-el/otomobil?fuel=LPG"
SAH_URL = "https://www.sahibinden.com/otomobil?price_max=500000"
GIRIS_URL = "https://secure.sahibinden.com/giris?return_url=x"
SIFRE = "cok-gizli-sifre-123"
DETAY_HTML = (Path(__file__).parent / "ornekler_tarama" / "arabam_detay.html").read_text(encoding="utf-8")


def liste(url, dokumanlar, sayfa=1, toplam_sayfa=3):
    return {"sayfa": SayfaBilgisi(url, "LPG", "", '<script>window.model={"Documents":[]}</script>'),
            "oku": {"veri": {"Total": 150, "TotalPages": toplam_sayfa, "Page": sayfa, "Documents": dokumanlar}}}


def dogrulama(url):
    return {"sayfa": SayfaBilgisi(url, "Bir dakika lütfen...", "", "<html></html>")}


def giris():
    return {"sayfa": SayfaBilgisi(GIRIS_URL, "sahibinden.com Giriş", "Giriş yap", "<html>giris</html>")}


def sah_liste(url):
    tablo = sahibinden_tablo([sahibinden_satir(901), sahibinden_satir(902)])
    return {"sayfa": SayfaBilgisi(url, "Otomobil", "", tablo),
            "oku": {"veri": {"html": tablo, "toplam_metni": "2 ilan"}}}


class SahteTarayici:
    """`sayfalar[url]`: o adrese her gidişte sırayla dönecek sayfalar (son eleman tekrar eder).
    `yenilemeler`: `yenile()` çağrılarında sırayla dönecek sayfalar (boşsa mevcut sayfa)."""

    def __init__(self, sayfalar, yenilemeler=None, giris_sonucu=None):
        self.sayfalar = {u: list(v) for u, v in sayfalar.items()}
        self.yenilemeler = list(yenilemeler or [])
        self.giris_sonucu = giris_sonucu
        self.cagrilar = []
        self.mevcut = None

    def ac(self, site):
        self.cagrilar.append(("ac", site))

    def kapat(self):
        self.cagrilar.append(("kapat",))

    def git(self, url):
        self.cagrilar.append(("git", url))
        liste_ = self.sayfalar.get(url)
        if not liste_:
            raise RuntimeError(f"beklenmeyen adres {url}")
        self.mevcut = liste_.pop(0) if len(liste_) > 1 else liste_[0]
        return self.mevcut["sayfa"]

    def oku(self, ad):
        self.cagrilar.append(("oku", ad))
        return self.mevcut["oku"]

    def yenile(self):
        self.cagrilar.append(("yenile",))
        if self.yenilemeler:
            self.mevcut = self.yenilemeler.pop(0)
        return self.mevcut["sayfa"]

    def giris_doldur(self, eposta, sifre):
        self.cagrilar.append(("giris_doldur", eposta))
        self.mevcut = self.giris_sonucu
        return self.mevcut["sayfa"]

    def gidilen(self):
        return [c[1] for c in self.cagrilar if c[0] == "git"]


@pytest.fixture
def bildirimler(monkeypatch):
    giden = []
    monkeypatch.setattr(bildirim, "gonder", lambda metin, session=None: giden.append(metin) or True)
    monkeypatch.setattr(bildirim, "kayit_bildirimi_gonder", lambda metin: giden.append(metin) or True)
    return giden


@pytest.fixture
def ollama(monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_cikar", lambda metin: {})


def arama_yap(session, **ayar):
    a = Arama(ad="LPG", filtreler={"yakitlar": ["benzin_lpg"]},
              linkler={"arabam_ozel": [LISTE_URL], "sahibinden": [SAH_URL]}, saatler=[], bildirim=True,
              aktif=True, otomatik=True, program=[], tarama_ayarlari=ayar)
    session.add(a)
    session.flush()
    return a


def is_yap(session, arama, mod="hizli", site="arabam"):
    i = TaramaIsi(arama_id=arama.id if arama else None, site=site, mod=mod, tetikleyen="elle",
                  durum="calisiyor", planlanan=SIMDI, baslangic=SIMDI, devam_istendi=False, iptal_istendi=False)
    session.add(i)
    session.flush()
    return i


def ortam(session, tarayici, bekle=None, eposta=None, sifre=None):
    beklenen = []

    def _bekle(sn):
        beklenen.append(sn)
        if bekle:
            bekle(sn)

    o = Ortam(session=session, tarayici=tarayici, bekle=_bekle, simdi=lambda: SIMDI, eposta=eposta, sifre=sifre,
              rastgele=lambda a, b: (a + b) / 2)
    o.beklenen = beklenen
    return o


def calistir(session, o, is_):
    isci.isi_calistir(o, is_.id)
    session.refresh(is_)
    return is_


def test_hizli_iki_sayfa_kaydeder(session, bildirimler):
    a = arama_yap(session, azami_sayfa=2, erken_dur=False)
    t = SahteTarayici({LISTE_URL: [liste(LISTE_URL, [arabam_lpg(1), arabam_lpg(2)])],
                       LISTE_URL + "&page=2": [liste(LISTE_URL, [arabam_lpg(3)], sayfa=2)]})
    o = ortam(session, t)
    i = calistir(session, o, is_yap(session, a))
    assert (i.durum, i.sayfa_sayisi, i.ilan_okunan, i.yeni) == ("bitti", 2, 3, 3)
    assert i.bitis == SIMDI
    assert len(session.scalars(select(Yakalama).where(Yakalama.arama_id == a.id)).all()) == 2
    assert o.beklenen == [30.0]
    assert t.cagrilar[0] == ("ac", "arabam") and t.cagrilar[-1] == ("kapat",)
    assert len(bildirimler) == 1 and "ilk kayıt: 3 ilan" in bildirimler[0]


def test_erken_dur_yeni_yoksa(session, bildirimler):
    a = arama_yap(session, azami_sayfa=3)
    sayfa1 = liste(LISTE_URL, [arabam_lpg(1)])
    t = SahteTarayici({LISTE_URL: [sayfa1]})
    calistir(session, ortam(session, t), is_yap(session, a))
    t2 = SahteTarayici({LISTE_URL: [sayfa1]})
    o = ortam(session, t2)
    i = calistir(session, o, is_yap(session, a))
    assert (i.durum, i.sayfa_sayisi, i.yeni) == ("bitti", 1, 0)
    assert t2.gidilen() == [LISTE_URL]


def test_son_sayfada_durur(session, bildirimler):
    a = arama_yap(session, azami_sayfa=3, erken_dur=False)
    t = SahteTarayici({LISTE_URL: [liste(LISTE_URL, [arabam_lpg(1)], toplam_sayfa=1)]})
    assert calistir(session, ortam(session, t), is_yap(session, a)).sayfa_sayisi == 1


def test_link_yoksa_atlanir(session, bildirimler):
    a = arama_yap(session)
    a.linkler = {"arabam_ozel": [LISTE_URL], "sahibinden": []}
    t = SahteTarayici({})
    i = calistir(session, ortam(session, t), is_yap(session, a, site="sahibinden"))
    assert (i.durum, i.sebep) == ("atlandi", "Bu arama için sahibinden.com linki yok")
    assert t.cagrilar == []


def test_dogrulama_ekraninda_kullanici_beklenir(session, bildirimler):
    a = arama_yap(session)
    t = SahteTarayici({LISTE_URL: [dogrulama(LISTE_URL)]})
    i = calistir(session, ortam(session, t), is_yap(session, a))
    assert (i.durum, i.sebep) == ("atlandi", "Kullanıcı beklendi, süre doldu")
    assert session.scalars(select(Yakalama).where(Yakalama.arama_id == a.id)).all() == []
    assert len(bildirimler) == 1 and "6080" in bildirimler[0]


def test_dogrulama_kendiliginden_gecerse_devam(session, bildirimler):
    a = arama_yap(session, azami_sayfa=1)
    t = SahteTarayici({LISTE_URL: [dogrulama(LISTE_URL)]}, yenilemeler=[liste(LISTE_URL, [arabam_lpg(1)])])
    i = calistir(session, ortam(session, t), is_yap(session, a))
    assert (i.durum, i.ilan_okunan) == ("bitti", 1)


def test_kullanici_devam_derse_surer(session, bildirimler):
    a = arama_yap(session, azami_sayfa=1)
    is_ = is_yap(session, a)
    t = SahteTarayici({LISTE_URL: [dogrulama(LISTE_URL), liste(LISTE_URL, [arabam_lpg(1)])]},
                      yenilemeler=[dogrulama(LISTE_URL)] * 6 + [liste(LISTE_URL, [arabam_lpg(1)])])

    def bekle(sn):
        if is_.durum == "kullanici_bekleniyor":
            is_.devam_istendi = True
            session.flush()

    i = calistir(session, ortam(session, t, bekle=bekle), is_)
    assert (i.durum, i.ilan_okunan, i.sebep) == ("bitti", 1, None)


def test_otomatik_giris_basarili(session, bildirimler):
    a = arama_yap(session, azami_sayfa=1)
    t = SahteTarayici({SAH_URL: [giris(), sah_liste(SAH_URL)]}, giris_sonucu=sah_liste(SAH_URL))
    i = calistir(session, ortam(session, t, eposta="ben@ornek.invalid", sifre=SIFRE), is_yap(session, a, site="sahibinden"))
    assert (i.durum, i.ilan_okunan) == ("bitti", 2)
    assert ("giris_doldur", "ben@ornek.invalid") in t.cagrilar
    o = oturum_oku(session, "sahibinden")
    assert o["son_giris"] and o["basarisiz"] is False


def test_otomatik_giris_basarisiz_tekrar_denemez(session, bildirimler):
    a = arama_yap(session, azami_sayfa=1)
    t = SahteTarayici({SAH_URL: [giris()]}, giris_sonucu=giris())
    i = calistir(session, ortam(session, t, eposta="ben@ornek.invalid", sifre=SIFRE), is_yap(session, a, site="sahibinden"))
    assert i.durum == "atlandi"
    assert oturum_oku(session, "sahibinden")["basarisiz"] is True
    t2 = SahteTarayici({SAH_URL: [giris()]}, giris_sonucu=giris())
    calistir(session, ortam(session, t2, eposta="ben@ornek.invalid", sifre=SIFRE), is_yap(session, a, site="sahibinden"))
    assert not any(c[0] == "giris_doldur" for c in t2.cagrilar)


def test_otomatik_giris_6_saatte_bir(session, bildirimler):
    oturum_yaz(session, "sahibinden", son_deneme=(SIMDI - timedelta(hours=2)).isoformat(), basarisiz=False)
    assert isci.giris_denenebilir_mi(oturum_oku(session, "sahibinden"), SIMDI) is False
    oturum_yaz(session, "sahibinden", son_deneme=(SIMDI - timedelta(hours=7)).isoformat())
    assert isci.giris_denenebilir_mi(oturum_oku(session, "sahibinden"), SIMDI) is True


def test_giris_sayfasi_hata_kaydina_yazilmaz(session, bildirimler, monkeypatch, caplog):
    yazilan = []
    monkeypatch.setattr(kayit, "_hata_kaydet", lambda *a, **k: yazilan.append(a))
    a = arama_yap(session, azami_sayfa=1)
    t = SahteTarayici({SAH_URL: [giris()]}, giris_sonucu=giris())
    with caplog.at_level(logging.DEBUG):
        calistir(session, ortam(session, t, eposta="ben@ornek.invalid", sifre=SIFRE), is_yap(session, a, site="sahibinden"))
    assert yazilan == []
    assert SIFRE not in caplog.text
    assert all(SIFRE not in m for m in bildirimler)


def test_giris_isi(session, bildirimler):
    t = SahteTarayici({isci.SAHIBINDEN_ANA: [giris()]}, giris_sonucu={
        "sayfa": SayfaBilgisi("https://www.sahibinden.com/", "sahibinden.com", "", "<html></html>")})
    i = calistir(session, ortam(session, t, eposta="ben@ornek.invalid", sifre=SIFRE),
                 is_yap(session, None, mod="giris", site="sahibinden"))
    assert i.durum == "bitti"
    assert oturum_oku(session, "sahibinden")["son_giris"]


def test_elle_giris_basarisiz_isaretini_kaldirir(session, bildirimler):
    oturum_yaz(session, "sahibinden", basarisiz=True)
    is_ = is_yap(session, None, mod="giris", site="sahibinden")
    ana = {"sayfa": SayfaBilgisi("https://www.sahibinden.com/", "sahibinden.com", "", "<html></html>")}
    t = SahteTarayici({isci.SAHIBINDEN_ANA: [giris(), ana]}, yenilemeler=[ana])

    def bekle(sn):
        if is_.durum == "kullanici_bekleniyor":
            is_.devam_istendi = True
            session.flush()

    i = calistir(session, ortam(session, t, bekle=bekle, eposta="ben@ornek.invalid", sifre=SIFRE), is_)
    assert i.durum == "bitti"
    assert oturum_oku(session, "sahibinden")["basarisiz"] is False


def _detayli_tarayici():
    dokumanlar = [arabam_lpg(n) for n in (1, 2, 3)]
    sayfalar = {LISTE_URL: [liste(LISTE_URL, dokumanlar, toplam_sayfa=1)]}
    for d in dokumanlar:
        url = "https://www.arabam.com" + d["Url"]
        sayfalar[url] = [{"sayfa": SayfaBilgisi(url, "Renault", "", DETAY_HTML)}]
    return SahteTarayici(sayfalar)


def test_detayli_aciklamalari_analiz_eder(session, bildirimler, ollama):
    a = arama_yap(session, azami_sayfa=1)
    o = ortam(session, _detayli_tarayici())
    i = calistir(session, o, is_yap(session, a, mod="detayli"))
    assert (i.durum, i.detay_acilan, i.analiz_edilen, i.aciklama_okunamayan) == ("bitti", 3, 3, 0)
    assert len(session.scalars(select(IlanDetayi)).all()) == 3
    assert o.beklenen == [22.5, 22.5, 22.5]
    assert "3 açıklama analiz edildi" in bildirimler[-1]


def test_ollama_hatasinda_tarama_devam_eder(session, bildirimler, monkeypatch):
    def patla(metin):
        raise ConnectionError("Ollama kapalı")

    monkeypatch.setattr(aciklama, "ollama_cikar", patla)
    a = arama_yap(session, azami_sayfa=1)
    i = calistir(session, ortam(session, _detayli_tarayici()), is_yap(session, a, mod="detayli"))
    assert (i.durum, i.detay_acilan, i.analiz_edilen) == ("bitti", 3, 0)


def test_aciklama_okunamazsa_uyari(session, bildirimler, ollama):
    dokumanlar = [arabam_lpg(n) for n in range(1, 7)]
    sayfalar = {LISTE_URL: [liste(LISTE_URL, dokumanlar, toplam_sayfa=1)]}
    for d in dokumanlar:
        url = "https://www.arabam.com" + d["Url"]
        sayfalar[url] = [{"sayfa": SayfaBilgisi(url, "Renault", "", "<html><body>kaldırıldı</body></html>")}]
    a = arama_yap(session, azami_sayfa=1)
    i = calistir(session, ortam(session, SahteTarayici(sayfalar)), is_yap(session, a, mod="detayli"))
    assert (i.durum, i.detay_acilan, i.aciklama_okunamayan) == ("bitti", 6, 6)
    assert "okunamadı" in i.sebep
    assert any("okunamadı" in m for m in bildirimler)


def test_gunluk_sayfa_siniri(session, bildirimler):
    genel_yaz(session, GenelTaramaAyarlari(gunluk_sayfa=1))
    a = arama_yap(session)
    onceki = is_yap(session, a)
    onceki.durum, onceki.sayfa_sayisi = "bitti", 1
    t = SahteTarayici({})
    i = calistir(session, ortam(session, t), is_yap(session, a))
    assert (i.durum, i.sebep) == ("atlandi", "Günlük sayfa sınırı doldu")
    assert t.gidilen() == []
    assert len(bildirimler) == 1 and "Günlük sayfa sınırı doldu" in bildirimler[0]


def test_aramaya_ozel_gunluk_sayfa_siniri_ve_bekleme(session, bildirimler):
    genel_yaz(session, GenelTaramaAyarlari(gunluk_sayfa=1))
    a = arama_yap(session, ozel={"gunluk_sayfa": 5})
    onceki = is_yap(session, a)
    onceki.durum, onceki.sayfa_sayisi = "bitti", 1
    i = calistir(session, ortam(session, SahteTarayici({})), is_yap(session, a))
    assert i.sebep != "Günlük sayfa sınırı doldu"


def test_gunluk_detay_siniri(session, bildirimler, ollama):
    genel_yaz(session, GenelTaramaAyarlari(gunluk_detay=2))
    a = arama_yap(session, azami_sayfa=1)
    i = calistir(session, ortam(session, _detayli_tarayici()), is_yap(session, a, mod="detayli"))
    assert (i.durum, i.detay_acilan, i.sebep) == ("bitti", 2, "Günlük detay sınırı doldu")


def test_iptal_istendi(session, bildirimler):
    a = arama_yap(session, azami_sayfa=3, erken_dur=False)
    is_ = is_yap(session, a)
    t = SahteTarayici({LISTE_URL: [liste(LISTE_URL, [arabam_lpg(1)])],
                       LISTE_URL + "&page=2": [liste(LISTE_URL, [arabam_lpg(2)], sayfa=2)]})

    def bekle(sn):
        is_.iptal_istendi = True
        session.flush()

    i = calistir(session, ortam(session, t, bekle=bekle), is_)
    assert (i.durum, i.sayfa_sayisi) == ("iptal", 1)
    assert t.cagrilar[-1] == ("kapat",)


def test_beklenmeyen_hata_isciyi_cokertmez(session, bildirimler):
    a = arama_yap(session)
    t = SahteTarayici({})
    i = calistir(session, ortam(session, t), is_yap(session, a))
    assert i.durum == "hata" and i.sebep.startswith("RuntimeError: beklenmeyen adres")
    assert t.cagrilar[-1] == ("kapat",)
    assert any("RuntimeError" in m for m in bildirimler)


def test_okuyucu_hatasi_yapi_degisti(session, bildirimler):
    a = arama_yap(session)
    t = SahteTarayici({LISTE_URL: [{"sayfa": liste(LISTE_URL, [])["sayfa"], "oku": {"hata": "ilan listesi yok"}}]})
    i = calistir(session, ortam(session, t), is_yap(session, a))
    assert i.durum == "hata" and "ilan listesi yok" in i.sebep


def test_tanınmayan_liste_sayfasi_hata(session, bildirimler):
    a = arama_yap(session)
    t = SahteTarayici({LISTE_URL: [{"sayfa": SayfaBilgisi(LISTE_URL, "arabam", "", "<html></html>")}]})
    i = calistir(session, ortam(session, t), is_yap(session, a))
    assert (i.durum, i.sebep) == ("hata", "Sayfa tanınmadı: sonuç listesi bulunamadı")


HASAR_HTML = (Path(__file__).parent / "ornekler_tarama" / "arabam_hasar.html").read_text(encoding="utf-8")


def test_detayli_hasar_bolumunu_saklar(session, bildirimler, ollama):
    dokumanlar = [arabam_lpg(1)]
    url = "https://www.arabam.com" + dokumanlar[0]["Url"]
    t = SahteTarayici({LISTE_URL: [liste(LISTE_URL, dokumanlar, toplam_sayfa=1)],
                       url: [{"sayfa": SayfaBilgisi(url, "Renault", "", HASAR_HTML)}]})
    a = arama_yap(session, azami_sayfa=1)
    i = calistir(session, ortam(session, t), is_yap(session, a, mod="detayli"))
    ilan = session.scalar(select(Ilan))
    assert i.durum == "bitti" and ilan.site_hasar["parcalar"]["kaput"] == "degisen"
    assert ilan.hasar["kaynaklar"] == ["site", "aciklama"]


def test_detayli_foto_listesini_saklar_analiz_etmez(session, bildirimler, ollama):
    from app.models import IlanFotografi
    dokumanlar = [arabam_lpg(1)]
    url = "https://www.arabam.com" + dokumanlar[0]["Url"]
    no = str(dokumanlar[0]["Id"])
    foto = (f'<img src="https://arbstorage.mncdn.com/ilanfotograflari/2026/09/10/{no}/'
            f'da3ae7be-396f-4441-a4c3-2ad796c00217_image_for_silan_{no}_580x435.jpg">')
    t = SahteTarayici({LISTE_URL: [liste(LISTE_URL, dokumanlar, toplam_sayfa=1)],
                       url: [{"sayfa": SayfaBilgisi(url, "Renault", "", DETAY_HTML + foto)}]})
    calistir(session, ortam(session, t), is_yap(session, arama_yap(session, azami_sayfa=1), mod="detayli"))
    f = session.scalars(select(IlanFotografi)).all()
    assert [(x.url.endswith(f"_{no}_1920x1080.jpg"), x.durum) for x in f] == [(True, "bekliyor")]


def test_aciklama_okunamasa_da_hasar_saklanir(session, bildirimler, ollama):
    dokumanlar = [arabam_lpg(1)]
    url = "https://www.arabam.com" + dokumanlar[0]["Url"]
    yalniz_hasar = HASAR_HTML.replace('id="tab-description" class="tab-description"', 'id="baska"')
    t = SahteTarayici({LISTE_URL: [liste(LISTE_URL, dokumanlar, toplam_sayfa=1)],
                       url: [{"sayfa": SayfaBilgisi(url, "Renault", "", yalniz_hasar)}]})
    a = arama_yap(session, azami_sayfa=1)
    i = calistir(session, ortam(session, t), is_yap(session, a, mod="detayli"))
    ilan = session.scalar(select(Ilan))
    assert i.aciklama_okunamayan == 1 and ilan.hasar["kaynaklar"] == ["site"]


def _iki_sayfali_detayli(ikinci_detay_patlar=False):
    s1 = [arabam_lpg(n) for n in (1, 2)]
    s2 = [arabam_lpg(n) for n in (3, 4)]
    sayfalar = {LISTE_URL: [liste(LISTE_URL, s1, toplam_sayfa=2)],
                LISTE_URL + "&page=2": [liste(LISTE_URL, s2, sayfa=2, toplam_sayfa=2)]}
    for d in s1 + s2:
        url = "https://www.arabam.com" + d["Url"]
        sayfalar[url] = [{"sayfa": SayfaBilgisi(url, "Renault", "", DETAY_HTML)}]
    if ikinci_detay_patlar:
        del sayfalar["https://www.arabam.com" + s2[0]["Url"]]  # SahteTarayici beklenmeyen adreste hata verir
    return SahteTarayici(sayfalar), s1, s2


def test_sayfa_sayfa_once_sayfanin_detaylari(session, bildirimler, ollama):
    t, s1, s2 = _iki_sayfali_detayli()
    a = arama_yap(session, azami_sayfa=2, erken_dur=False)
    i = calistir(session, ortam(session, t), is_yap(session, a, mod="detayli"))
    assert i.durum == "bitti" and i.detay_acilan == 4
    gidilen = t.gidilen()
    assert gidilen[0] == LISTE_URL
    assert gidilen.index(LISTE_URL + "&page=2") == 3  # önce 1. sayfanın iki detayı
    assert {u.rsplit("/", 1)[1] for u in gidilen[1:3]} == {"1", "2"}
    assert {u.rsplit("/", 1)[1] for u in gidilen[4:]} == {"3", "4"}
    assert all(x.detay_zamani == SIMDI for x in session.scalars(select(Ilan)))


def test_detay_yarida_kalirsa_biten_sayfalar_tam_kalanlar_eksik(session, bildirimler, ollama):
    t, s1, s2 = _iki_sayfali_detayli(ikinci_detay_patlar=True)
    a = arama_yap(session, azami_sayfa=2, erken_dur=False)
    i = calistir(session, ortam(session, t), is_yap(session, a, mod="detayli"))
    assert i.durum == "hata"
    zaman = {x.kaynak_ilan_no: x.detay_zamani for x in session.scalars(select(Ilan))}
    assert zaman["1"] == SIMDI and zaman["2"] == SIMDI
    assert zaman["3"] is None and zaman["4"] is None
    assert len(session.scalars(select(IlanDetayi)).all()) == 2


def test_detay_butcesi_sayfalar_arasinda_ortak(session, bildirimler, ollama):
    t, _, _ = _iki_sayfali_detayli()
    a = arama_yap(session, azami_sayfa=2, azami_detay=3, erken_dur=False)
    i = calistir(session, ortam(session, t), is_yap(session, a, mod="detayli"))
    assert i.detay_acilan == 3
    assert sum(1 for x in session.scalars(select(Ilan)) if x.detay_zamani is None) == 1


def test_hizli_taramada_detay_zamani_bos(session, bildirimler):
    a = arama_yap(session, azami_sayfa=1)
    calistir(session, ortam(session, SahteTarayici({LISTE_URL: [liste(LISTE_URL, [arabam_lpg(1)], toplam_sayfa=1)]})),
             is_yap(session, a))
    assert session.scalar(select(Ilan)).detay_zamani is None


def test_eksik_detay_isi_yalniz_eksiklere_girer(session, bildirimler, ollama):
    t, s1, s2 = _iki_sayfali_detayli()
    a = arama_yap(session, azami_sayfa=2, erken_dur=False)
    calistir(session, ortam(session, SahteTarayici(t.sayfalar | {})), is_yap(session, a))  # hızlı: hepsi eksik
    ilk = session.scalar(select(Ilan).where(Ilan.kaynak_ilan_no == "1"))
    ilk.detay_zamani = SIMDI  # biri zaten tamam
    session.flush()
    t2, _, _ = _iki_sayfali_detayli()
    i = calistir(session, ortam(session, t2), is_yap(session, a, mod="eksik"))
    assert (i.durum, i.detay_acilan, i.sayfa_sayisi) == ("bitti", 3, 0)
    assert all("/ilan/" in u for u in t2.gidilen())
    assert not any(u.endswith("/1") for u in t2.gidilen())
    assert all(x.detay_zamani is not None for x in session.scalars(select(Ilan)))
