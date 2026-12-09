from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.config import ayarlar
from app.models import Arama, AramaIlan, FiyatGoruntusu, Ilan, MarkaModelAgaci
from app.kayit import yakalama_isle
from tests.ornekler import arabam_lpg, arabam_sayfa, sahibinden_satir, sahibinden_tablo

T0 = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)
T1 = T0 + timedelta(hours=11)
URL = "https://www.arabam.com/ikinci-el/otomobil?fuel=LPG"
FILTRE = {"yakitlar": ["benzin_lpg"], "yil_min": 2008, "fiyat_max": 500000, "km_max": 220000}


@pytest.fixture
def arama(session):
    a = Arama(ad="LPG ≤500k", filtreler=FILTRE, linkler={}, saatler=["09:00", "20:00"], bildirim=True, aktif=True)
    session.add(a)
    session.flush()
    return a


def goruntu_sayisi(session):
    return session.scalar(select(func.count()).select_from(FiyatGoruntusu))


def test_ilk_kayit(session, arama):
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1), arabam_lpg(2)]), simdi=T0)
    assert s.ilk_kayit is True
    assert s.yakalama.durum == "tamam"
    assert (s.yakalama.okunan, s.yakalama.yeni) == (2, 2)
    assert len(s.yeni_ilanlar) == 2
    assert goruntu_sayisi(session) == 2
    ilan = session.scalars(select(Ilan).where(Ilan.kaynak_ilan_no == "1")).one()
    assert (ilan.marka_anahtar, ilan.model_anahtar) == ("renault", "clio")
    assert ilan.ilk_gorulme == T0


def test_ayni_sayfa_iki_kez(session, arama):
    veri = arabam_sayfa([arabam_lpg(1), arabam_lpg(2)])
    yakalama_isle(session, arama, "arabam", URL, veri, simdi=T0)
    s = yakalama_isle(session, arama, "arabam", URL, veri, simdi=T1)
    assert s.ilk_kayit is False
    assert (s.yakalama.yeni, s.yakalama.fiyat_degisen) == (0, 0)
    assert s.yeni_ilanlar == [] and s.dusenler == []
    assert goruntu_sayisi(session) == 2
    ilan = session.scalars(select(Ilan).where(Ilan.kaynak_ilan_no == "1")).one()
    assert ilan.son_gorulme == T1 and ilan.ilk_gorulme == T0


def test_fiyat_dususu(session, arama):
    yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1, fiyat=450000)]), simdi=T0)
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1, fiyat=430000)]), simdi=T1)
    assert s.yakalama.fiyat_degisen == 1
    [(ilan, eski, yeni)] = s.dusenler
    assert (ilan.kaynak_ilan_no, eski, yeni) == ("1", 450000, 430000)
    assert ilan.son_fiyat == 430000
    assert goruntu_sayisi(session) == 2  # ilk görülme + değişim


def test_fiyat_artisi_dusus_sayilmaz(session, arama):
    yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1, fiyat=450000)]), simdi=T0)
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1, fiyat=470000)]), simdi=T1)
    assert s.yakalama.fiyat_degisen == 1 and s.dusenler == []


def test_filtre_disi_sayilir(session, arama):
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1, yil=2005)]), simdi=T0)
    assert (s.yakalama.okunan, s.yakalama.filtre_disi, s.yakalama.yeni) == (1, 1, 0)
    bag = session.scalars(select(AramaIlan)).one()
    assert bag.filtre_ici is False


def test_toplam_var_ilan_yok_hata(session, arama, tmp_path, monkeypatch):
    monkeypatch.setattr(ayarlar, "hata_dizini", str(tmp_path))
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([], toplam=500), simdi=T0)
    assert s.yakalama.durum == "hata"
    assert s.yakalama.hata_turu == "yapi_degisti"
    assert len(list(tmp_path.iterdir())) == 1


def test_eksik_alan_orani_hata(session, arama, tmp_path, monkeypatch):
    monkeypatch.setattr(ayarlar, "hata_dizini", str(tmp_path))
    eksik = [arabam_lpg(i) | {"Km": ""} for i in range(1, 4)]
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa(eksik + [arabam_lpg(9)]), simdi=T0)
    assert s.yakalama.durum == "hata"


def test_sifir_sonuc_hata_degil(session, arama):
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([], toplam=0), simdi=T0)
    assert s.yakalama.durum == "tamam"
    assert s.yakalama.okunan == 0


def test_yapi_degisti_hata_kaydi(session, arama, tmp_path, monkeypatch):
    monkeypatch.setattr(ayarlar, "hata_dizini", str(tmp_path))
    s = yakalama_isle(session, arama, "sahibinden", "https://www.sahibinden.com/x",
                      {"html": "<p>Tarayıcınızı kontrol ediyoruz</p>"}, simdi=T0)
    assert s.yakalama.durum == "hata"
    assert "tablosu bulunamadı" in s.yakalama.hata_mesaji


def test_hata_sonrasi_ilk_kayit_hala_ilk(session, arama, tmp_path, monkeypatch):
    monkeypatch.setattr(ayarlar, "hata_dizini", str(tmp_path))
    yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([], toplam=5), simdi=T0)
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1)]), simdi=T1)
    assert s.ilk_kayit is True


def test_sahibinden_kaydi(session, arama):
    html = sahibinden_tablo([sahibinden_satir(77, yil="2012", fiyat="400.000 TL")])
    s = yakalama_isle(session, arama, "sahibinden", "https://www.sahibinden.com/x", {"html": html}, simdi=T0)
    assert s.yakalama.durum == "tamam" and s.yakalama.yeni == 1


def test_marka_agaci_guncellenir(session, arama):
    veri = arabam_sayfa([arabam_lpg(1)]) | {"facets": [{"Items": [{"SubCategories": [
        {"Name": "Fiat", "IsBrand": True, "AbsoluteUrl": "otomobil/fiat"}]}]}]}
    yakalama_isle(session, arama, "arabam", URL, veri, simdi=T0)
    agac = session.get(MarkaModelAgaci, "arabam")
    assert agac.agac["markalar"][0]["anahtar"] == "fiat"


def test_ayni_ilan_ayni_sayfada_iki_kez(session, arama):
    s = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1), arabam_lpg(1)]), simdi=T0)
    assert s.yakalama.durum == "tamam"
    assert s.yakalama.yeni == 1
    assert len(s.yeni_ilanlar) == 1


def test_ilan_silinince_analizler_silinir(session, arama):
    from app.models import AiYaniti, Degerleme, IlanDetayi

    yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1)]), simdi=T0)
    ilan = session.scalar(select(Ilan))
    session.add_all([
        IlanDetayi(ilan_id=ilan.id, metin_ozeti="x", alanlar={}, kaynak="kural", durum="tamam", zaman=T0),
        Degerleme(ilan_id=ilan.id, adil_deger=1, alt=1, ust=1, sapma_yuzde=0, orneklem=30, zaman=T0),
        AiYaniti(ilan_id=ilan.id, tur="sorular", girdi_ozeti="y", icerik={}, model="m", zaman=T0),
    ])
    session.flush()
    session.delete(ilan)
    session.flush()
    session.expire_all()
    for tablo in (IlanDetayi, Degerleme, AiYaniti):
        assert session.scalar(select(func.count()).select_from(tablo)) == 0


def test_sonuclari_birlestir_toplar(session, arama):
    from app.kayit import sonuclari_birlestir

    a = yakalama_isle(session, arama, "arabam", URL, arabam_sayfa([arabam_lpg(1), arabam_lpg(2)]), simdi=T0)
    b = yakalama_isle(session, arama, "arabam", URL + "&page=2", arabam_sayfa([arabam_lpg(3)], sayfa=2), simdi=T0)
    s = sonuclari_birlestir([a, b])
    assert s.yakalama.okunan == 3
    assert s.yakalama.yeni == 3
    assert s.yakalama.durum == "tamam"
    assert s.yakalama.zaman == T0
    assert len(s.yeni_ilanlar) == 3
    assert s.ilk_kayit is True
    assert s.yakalama not in session


def test_kayit_sonrasi_hata_durumunda_none(session, arama, tmp_path, monkeypatch):
    from app.kayit import kayit_sonrasi

    monkeypatch.setattr(ayarlar, "hata_dizini", str(tmp_path))
    s = yakalama_isle(session, arama, "sahibinden", "https://www.sahibinden.com/x", {"html": "<html></html>"}, simdi=T0)
    assert s.yakalama.durum == "hata"
    assert kayit_sonrasi(session, arama, s) is None
