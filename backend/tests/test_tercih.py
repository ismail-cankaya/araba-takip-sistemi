from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import bildirim, satici, tercih
from app.db import get_session
from app.kayit import YakalamaSonucu
from app.main import app
from app.models import Arama, Degerleme, Yakalama
from tests.yardimci import SIMDI, ilan_ekle, pazar_ekle


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def reddet(session, no, neden, **k):
    i = ilan_ekle(session, no, fiyat=k.pop("fiyat", 500000), ilgilenmiyorum=True, ilgilenmeme_nedeni=neden, **k)
    return i


def sapma(session, i, s):
    session.add(Degerleme(ilan_id=i.id, adil_deger=1, alt=1, ust=1, sapma_yuzde=s, orneklem=30, zaman=SIMDI))
    session.flush()


def test_kurallar_en_az_iki_kez(session):
    reddet(session, 1, "renk", renk="Kırmızı")
    reddet(session, 2, "renk", renk="kırmızı")
    reddet(session, 3, "renk", renk="Yeşil")          # tek kez: kural olmaz
    reddet(session, 4, "konum", il="Van")
    reddet(session, 5, "konum", il="Van")
    reddet(session, 6, "satici", satici_tipi="galeri")
    reddet(session, 7, "satici", satici_tipi="galeri")
    reddet(session, 8, "km_yuksek", km=190000)
    reddet(session, 9, "km_yuksek", km=170000)
    a, b = reddet(session, 10, "pahali"), reddet(session, 11, "pahali")
    sapma(session, a, 6.0)
    sapma(session, b, 4.5)
    reddet(session, 12, "hasarli")
    reddet(session, 13, "hasarli")
    reddet(session, 14, "satilmis", renk="Mavi")
    reddet(session, 15, "satilmis", renk="Mavi")      # satılmış tercih değildir
    k = tercih.ogren(session)
    assert k.renkler == ["Kırmızı"] and k.iller == ["Van"] and k.satici_tipleri == ["galeri"]
    assert k.km_ust == 170000 and k.sapma_ust == 4.5 and k.hasarli is True


def test_uymayan_nedenler(session):
    k = tercih.Kurallar(renkler=["Kırmızı"], iller=["Van"], satici_tipleri=["galeri"], km_ust=170000,
                        sapma_ust=4.5, hasarli=True)
    i = ilan_ekle(session, 1, fiyat=1, renk="KIRMIZI", il="Van", satici_tipi="galeri", km=180000)
    assert tercih.uymayanlar(i, k, sapma=5.0, detay={"tramer_tutari": 12000}) == [
        "renk", "konum", "satıcı tipi", "km", "fiyat", "hasar"]
    j = ilan_ekle(session, 2, fiyat=1, renk="Beyaz", il="Ankara", km=100000)
    assert tercih.uymayanlar(j, k, sapma=-3.0, detay={"hasar_kaydi": False}) == []


def test_kisisel_puan(session):
    for n in range(4):
        ilan_ekle(session, 100 + n, fiyat=600000, yil=2018, km=60000 + n * 5000, vites="otomatik", takip=True)
        ilan_ekle(session, 200 + n, fiyat=400000, yil=2010, km=220000 + n * 5000, ilgilenmiyorum=True,
                  ilgilenmeme_nedeni="diger")
    m = tercih.puan_modeli(session)
    assert m is not None
    benzer = ilan_ekle(session, 300, fiyat=590000, yil=2018, km=70000, vites="otomatik")
    uzak = ilan_ekle(session, 301, fiyat=410000, yil=2010, km=230000)
    assert m.puan(benzer, None) >= 80 and m.puan(uzak, None) <= 20


def test_az_etiketle_puan_yok(session):
    ilan_ekle(session, 1, fiyat=1, takip=True)
    reddet(session, 2, "diger")
    assert tercih.puan_modeli(session) is None


def test_bildirimde_uymayanlar_sayilir():
    ar = Arama(id=7, ad="LPG", filtreler={}, linkler={}, saatler=[])
    from app.models import Ilan
    ilanlar = [Ilan(id=n, kaynak="arabam", kaynak_ilan_no=str(n), url=f"https://x/{n}", model_adi="Clio", yil=2014,
                    km=1, son_fiyat=1, ilgilenmiyorum=False) for n in (1, 2, 3)]
    s = YakalamaSonucu(yakalama=Yakalama(okunan=3, durum="tamam"), yeni_ilanlar=ilanlar)
    m = bildirim.kayit_ozeti_metni(ar, s, uymayanlar={2, 3})
    assert "1 yeni ilan:" in m and "https://x/1" in m and "https://x/2" not in m
    assert "2 yeni ilan tercihlerinize uymadığı için listelenmedi" in m


def test_api_neden_ve_satildi(session, istemci):
    i = ilan_ekle(session, 1, fiyat=1)
    d = istemci.patch(f"/api/ilanlar/{i.id}", json={"ilgilenmiyorum": True, "ilgilenmeme_nedeni": "satilmis"}).json()
    assert d["ilgilenmeme_nedeni"] == "satilmis" and d["satildi"] is True
    d = istemci.patch(f"/api/ilanlar/{i.id}", json={"ilgilenmiyorum": False}).json()
    assert d["ilgilenmeme_nedeni"] is None and d["satildi"] is True  # satıldı bilgisi kalır
    assert istemci.patch(f"/api/ilanlar/{i.id}", json={"ilgilenmeme_nedeni": "uydurma"}).status_code == 422


def test_api_tercihler_ve_sifirlama(session, istemci):
    reddet(session, 1, "renk", renk="Kırmızı")
    reddet(session, 2, "renk", renk="Kırmızı")
    t = istemci.get("/api/tercihler").json()
    assert t["kurallar"]["renkler"] == ["Kırmızı"] and t["red_sayisi"] == 2 and t["puan_hazir"] is False
    assert istemci.delete("/api/tercihler").status_code == 200
    assert istemci.get("/api/tercihler").json()["kurallar"]["renkler"] == []


def test_api_liste_kisisel_siralama_ve_etiket(session, istemci):
    for n in range(3):
        ilan_ekle(session, 100 + n, fiyat=600000, yil=2018, km=60000 + n * 5000, takip=True)
        reddet(session, 200 + n, "renk", yil=2010, km=220000, renk="Kırmızı")
    iyi = ilan_ekle(session, 300, fiyat=600000, yil=2018, km=65000, renk="Beyaz")
    kotu = ilan_ekle(session, 301, fiyat=600000, yil=2010, km=225000, renk="Kırmızı")
    ogeler = istemci.get("/api/ilanlar", params={"siralama": "kisisel"}).json()["ogeler"]
    sira = [o["id"] for o in ogeler]
    assert sira.index(iyi.id) < sira.index(kotu.id)
    etiket = {o["id"]: o["uymayan"] for o in ogeler}
    assert etiket[kotu.id] == ["renk"] and etiket[iyi.id] == []
    assert {o["id"]: o["kisisel_puan"] for o in ogeler}[iyi.id] >= 80


def test_satici_satildi_isaretini_kullanir(session):
    pazar_ekle(session, adet=1)
    s = ilan_ekle(session, 50, fiyat=1, ilk=SIMDI - timedelta(days=12), gorulme=SIMDI, satildi=True)
    assert [(i.id, g) for i, g in satici.kalkan_araclar(session, "renault", "clio", SIMDI)] == [(s.id, 12)]
