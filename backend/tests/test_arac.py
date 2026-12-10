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


def test_ayni_sitede_ayni_anda_yayinda_olan_eslesmez(session):
    e = eski_ilan(session, 1, gorulme=SIMDI)  # hâlâ yayında
    # diğer sitedeyse aynı anda yayında olması normal
    s = yeni_ilan(session, 3, kaynak="sahibinden")
    assert arac.eslestir(session, s) == e
    # aynı sitede aynı anda yayında olan benzer ilan farklı araçtır (gruptaki her ilanla uyuşmalı)
    assert arac.eslestir(session, yeni_ilan(session, 2)) is None


# --- Task 2: kayıt, bildirim, günlük özet ---
from datetime import date, datetime, timezone  # noqa: E402

from app import bildirim, ozet  # noqa: E402
from app.kayit import YakalamaSonucu, yakalama_isle  # noqa: E402
from app.models import Arama, Ilan, Yakalama  # noqa: E402
from tests.ornekler import arabam_lpg, arabam_sayfa  # noqa: E402

T0 = datetime(2026, 11, 10, 9, 0, tzinfo=timezone.utc)
T1 = T0 + timedelta(days=20)
URL = "https://www.arabam.com/ikinci-el/otomobil?fuel=LPG"


def kayit_aramasi(session):
    a = Arama(ad="LPG", filtreler={}, linkler={}, saatler=[], bildirim=True, aktif=True)
    session.add(a)
    session.flush()
    return a


def no(session, n):
    return session.scalars(select(Ilan).where(Ilan.kaynak_ilan_no == str(n))).one()


def test_kayitta_yeniden_yayin_yeni_sayilmaz(session):
    a = kayit_aramasi(session)
    yakalama_isle(session, a, "arabam", URL, arabam_sayfa([arabam_lpg(1)]), simdi=T0)
    s = yakalama_isle(session, a, "arabam", URL, arabam_sayfa([arabam_lpg(2)]), simdi=T1)
    i1, i2 = no(session, 1), no(session, 2)
    assert s.yeni_ilanlar == [] and s.yakalama.yeni == 0
    assert s.tekrar == [(i2, i1)]
    assert i2.arac_id == i1.arac_id is not None


def test_kayitta_yeniden_yayin_ucuzsa_dusus(session):
    a = kayit_aramasi(session)
    yakalama_isle(session, a, "arabam", URL, arabam_sayfa([arabam_lpg(1, fiyat=450000)]), simdi=T0)
    s = yakalama_isle(session, a, "arabam", URL, arabam_sayfa([arabam_lpg(2, fiyat=430000)]), simdi=T1)
    assert s.dusenler == [(no(session, 2), 450000, 430000)] and s.tekrar == []


def test_kayitta_isaretler_devralinir(session):
    a = kayit_aramasi(session)
    yakalama_isle(session, a, "arabam", URL, arabam_sayfa([arabam_lpg(1)]), simdi=T0)
    no(session, 1).ilgilenmiyorum = True
    no(session, 1).takip = True
    yakalama_isle(session, a, "arabam", URL, arabam_sayfa([arabam_lpg(2)]), simdi=T1)
    assert no(session, 2).ilgilenmiyorum is True and no(session, 2).takip is True


def _bildirim_ilani(n, kaynak="arabam", fiyat=455000, ilgilenmiyorum=False):
    return Ilan(id=n, kaynak=kaynak, kaynak_ilan_no=str(n), url=f"https://x/{n}", model_adi="Renault Clio 1.2 Joy",
                yil=2014, km=168000, son_fiyat=fiyat, ilgilenmiyorum=ilgilenmiyorum)


def test_bildirim_tekrar_bolumu():
    ar = Arama(id=7, ad="LPG", filtreler={}, linkler={}, saatler=[])
    yeniden = (_bildirim_ilani(2, fiyat=460000), _bildirim_ilani(1, fiyat=455000))
    diger_site = (_bildirim_ilani(3, kaynak="sahibinden"), _bildirim_ilani(1))
    gizli = (_bildirim_ilani(4, ilgilenmiyorum=True), _bildirim_ilani(1))
    s = YakalamaSonucu(yakalama=Yakalama(okunan=3, durum="tamam"), tekrar=[yeniden, diger_site, gizli])
    m = bildirim.kayit_ozeti_metni(ar, s)
    assert "Yeniden yayınlanan 1 ilan:" in m
    assert "Renault Clio 1.2 Joy: önceki ilan 455.000 TL, şimdi 460.000 TL\nhttps://x/2" in m
    assert "1 ilan diğer sitede zaten vardı" in m
    assert "https://x/4" not in m


def test_gunluk_ozet_yeniden_yayini_yeni_saymaz(session):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    ilan_ekle(session, 9, fiyat=1, km=50000)
    assert ozet.topla(session, date(2026, 12, 9), SIMDI)["yeni"] == 1
    assert e.arac_id == y.arac_id


# --- Task 3: analizler ---
from app import degerleme, pazarlik, piyasa, satici, sorular  # noqa: E402
from app.models import Degerleme  # noqa: E402
from tests.yardimci import pazar_ekle  # noqa: E402


def iki_sitede(session, no=500, **k):
    a = ilan_ekle(session, no, fiyat=700000, km=98000, renk="Beyaz", ilk=SIMDI - timedelta(days=3), **k)
    b = ilan_ekle(session, no + 1, fiyat=700000, km=98000, renk="Beyaz", kaynak="sahibinden",
                  ilk=SIMDI - timedelta(days=2), **k)
    assert arac.eslestir(session, b) == a
    return a, b


def test_degerleme_araci_bir_kez_sayar(session):
    pazar_ekle(session, adet=28)
    a, b = iki_sitede(session)
    assert degerleme.grup_ornek_sayisi(session, "renault", "clio", SIMDI) == 29
    assert degerleme.degerle(session, None, SIMDI) == 0
    ilan_ekle(session, 900, fiyat=650000, yil=2016, km=120000)
    assert degerleme.degerle(session, None, SIMDI) == 31
    assert session.get(Degerleme, a.id) is not None and session.get(Degerleme, b.id) is not None
    assert session.get(Degerleme, a.id).orneklem <= 30


def test_piyasa_araci_bir_kez_sayar(session):
    iki_sitede(session)
    ilan_ekle(session, 9, fiyat=600000, km=50000)
    o = piyasa.ozet(session, "renault", "clio", SIMDI)
    assert o["aktif_adet"] == 2 and len(o["dagilim"]) == 2
    assert o["haftalik"][-1]["adet"] == 2


def test_piyasa_yeniden_yayin_kalkmis_sayilmaz(session):
    eski_ilan(session)       # 20 gündür görülmüyor ama aynı araç yeniden yayında
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    o = piyasa.ozet(session, "renault", "clio", SIMDI)
    assert o["kalkan_adet"] == 0 and o["aktif_adet"] == 1


def test_satici_kalkan_ve_gun(session):
    e = eski_ilan(session, ilk=SIMDI - timedelta(days=100), gorulme=SIMDI - timedelta(days=70))
    y = yeni_ilan(session, ilk=SIMDI - timedelta(days=60), gorulme=SIMDI - timedelta(days=30))
    arac.eslestir(session, y)
    kalkanlar = satici.kalkan_araclar(session, "renault", "clio", SIMDI)
    assert [(i.id, g) for i, g in kalkanlar] == [(y.id, 70)]
    assert e.arac_id == y.arac_id


def test_pazarlik_ve_sorular_arac_gecmisini_kullanir(session):
    e = eski_ilan(session, ilk=SIMDI - timedelta(days=70), gorulme=SIMDI - timedelta(days=10),
                  fiyatlar=[(SIMDI - timedelta(days=70), 540000), (SIMDI - timedelta(days=10), 500000)])
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    g = arac.gecmis(session, y)
    o = pazarlik.oneri(y, None, None, SIMDI, g)
    assert any("en az 70 gündür" in x for x in o["gerekceler"])
    assert any("2 kez düşürülmüş" in x for x in o["gerekceler"])
    s = sorular.kural_sorulari(y, None, None, SIMDI, g)
    assert any("540.000 → 480.000" in x for x in s)
    assert sorular.ai_girdisi(y, None, None, SIMDI, g)["fiyat_gecmisi_tl"] == [540000, 500000, 480000]
    assert e.id != y.id


# --- Task 4: API ---
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import get_session  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api_detay_birlesik(session, istemci):
    e = eski_ilan(session, fiyatlar=[(ESKI - timedelta(days=30), 520000), (ESKI, 500000)])
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    olasi_ilan = yeni_ilan(session, 7, km=102000, kaynak="sahibinden")
    d = istemci.get(f"/api/ilanlar/{y.id}").json()
    assert [f["fiyat"] for f in d["fiyat_gecmisi"]] == [520000, 500000, 480000]
    assert [f["ilan_id"] for f in d["fiyat_gecmisi"]] == [e.id, e.id, y.id]
    assert [a["id"] for a in d["ayni_arac"]] == [e.id]
    assert [a["id"] for a in d["olasi_ayni"]] == [olasi_ilan.id]
    assert d["arac_gun"] >= 50  # en eski ilanın ilk görülmesinden (SIMDI - 50 gün)


def test_api_birlestir_ve_ayir(session, istemci):
    e = eski_ilan(session)
    y = yeni_ilan(session, km=103000)
    r = istemci.post(f"/api/ilanlar/{y.id}/ayni-arac", json={"diger_id": e.id})
    assert r.status_code == 200 and [a["id"] for a in r.json()["ayni_arac"]] == [e.id]
    r = istemci.delete(f"/api/ilanlar/{e.id}/arac")
    assert r.status_code == 200 and r.json()["ayni_arac"] == []
    assert istemci.get(f"/api/ilanlar/{y.id}").json()["olasi_ayni"] == []  # ayrılan çift önerilmez
    assert istemci.post(f"/api/ilanlar/{y.id}/ayni-arac", json={"diger_id": y.id}).status_code == 400


def test_api_liste_arac_ilan_sayisi(session, istemci):
    e = eski_ilan(session)
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    t = ilan_ekle(session, 9, fiyat=1, km=50000)
    sayilar = {o["id"]: o["arac_ilan_sayisi"] for o in istemci.get("/api/ilanlar").json()["ogeler"]}
    assert sayilar == {e.id: 2, y.id: 2, t.id: 1}


def test_api_pazarlik_arac_gecmisi(session, istemci, monkeypatch):
    from datetime import datetime

    from app.api import ilanlar

    class SabitSaat(datetime):
        @classmethod
        def now(cls, tz=None):
            return SIMDI

    monkeypatch.setattr(ilanlar, "datetime", SabitSaat)  # gün sayısı gerçek saate bağlı kalmasın
    eski_ilan(session, ilk=SIMDI - timedelta(days=70), gorulme=SIMDI - timedelta(days=10))
    y = yeni_ilan(session)
    arac.eslestir(session, y)
    o = istemci.get(f"/api/ilanlar/{y.id}/pazarlik").json()
    assert any("en az 70 gündür" in g for g in o["gerekceler"])
