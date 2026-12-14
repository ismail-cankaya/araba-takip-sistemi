from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import aciklama, analiz_kuyrugu, fotograf
from app.db import get_session
from app.main import app
from app.models import AciklamaSurumu, Arama, IlanDetayi, IlanFotografi, TaramaIsi
from tests.yardimci import ilan_ekle

SIMDI = datetime.now(timezone.utc)


def _foto(session, ilan, durum="bekliyor", surum=0, aktif=True):
    session.add(IlanFotografi(ilan_id=ilan.id, url=f"u{ilan.id}-{durum}-{surum}", sira=0, aktif=aktif, durum=durum,
                              surum=surum, ilk_gorulme=SIMDI))
    session.flush()


@pytest.fixture(autouse=True)
def temiz():
    analiz_kuyrugu.son_calisma = None
    yield
    fotograf._calisan.clear()


def test_foto_sirasi_oncelik(session):
    eski = ilan_ekle(session, 1, fiyat=1, gorulme=SIMDI - timedelta(days=30), detay_zamani=SIMDI - timedelta(days=30))
    yeni = ilan_ekle(session, 2, fiyat=1, gorulme=SIMDI, detay_zamani=SIMDI)
    onceki = ilan_ekle(session, 3, fiyat=1, gorulme=SIMDI, detay_zamani=SIMDI - timedelta(days=2))
    red = ilan_ekle(session, 4, fiyat=1, gorulme=SIMDI, detay_zamani=SIMDI, ilgilenmiyorum=True)
    bitmis = ilan_ekle(session, 5, fiyat=1, gorulme=SIMDI, detay_zamani=SIMDI)
    surumu_eski = ilan_ekle(session, 6, fiyat=1, gorulme=SIMDI, detay_zamani=SIMDI - timedelta(days=5))
    for i in (eski, yeni, onceki, red):
        _foto(session, i)
    _foto(session, bitmis, durum="tamam", surum=fotograf.SURUM)
    _foto(session, bitmis, durum="hata", surum=fotograf.SURUM)  # hatalı yeniden denenmez
    _foto(session, surumu_eski, durum="tamam", surum=fotograf.SURUM - 1)
    _foto(session, ilan_ekle(session, 7, fiyat=1), aktif=False)  # sayfadan kalkmış foto
    assert analiz_kuyrugu.foto_sirasi(session, SIMDI) == [yeni.id, onceki.id, surumu_eski.id, red.id, eski.id]


def test_tarama_surerken_calismaz(session):
    a = Arama(ad="x", filtreler={}, linkler={}, saatler=[])
    session.add(a)
    session.flush()
    session.add(TaramaIsi(arama_id=a.id, site="arabam", mod="hizli", tetikleyen="elle", durum="calisiyor", planlanan=SIMDI))
    _foto(session, ilan_ekle(session, 1, fiyat=1))
    r = analiz_kuyrugu.calistir(session, simdi=SIMDI)
    assert r["durdu"] == "tarama sürüyor" and r["fotograf_ilan"] == 0


def test_calistir_risk_aciklama_fotograf_ve_model_hatasi(session, monkeypatch):
    i1 = ilan_ekle(session, 1, fiyat=1, gorulme=SIMDI, detay_zamani=SIMDI)
    i1.site_hasar = {"parcalar": {"kaput": "degisen"}}  # risk profili yok: yenilenmeli
    i2 = ilan_ekle(session, 2, fiyat=1, gorulme=SIMDI, detay_zamani=SIMDI - timedelta(days=1))
    session.add(IlanDetayi(ilan_id=i2.id, metin_ozeti="x", alanlar={"surum": 1}, kaynak="kural", durum="tamam", zaman=SIMDI))
    session.add(AciklamaSurumu(ilan_id=i2.id, metin_ozeti="a", ham_metin="eski metin", ilk_gorulme=SIMDI - timedelta(days=3),
                               son_gorulme=SIMDI - timedelta(days=3)))
    session.add(AciklamaSurumu(ilan_id=i2.id, metin_ozeti="b", ham_metin="güncel metin", ilk_gorulme=SIMDI, son_gorulme=SIMDI))
    for i in (i1, i2):
        _foto(session, i)
    session.flush()
    metinler, fotolar = [], []
    monkeypatch.setattr(aciklama, "analiz_et", lambda s, ilan, metin, simdi=None: (
        metinler.append((ilan.id, metin)) or SimpleNamespace(durum="tamam", hata=None)))

    def foto(s, ilan_id, simdi=None):
        fotolar.append(ilan_id)
        assert fotograf.calisiyor_mu(ilan_id)  # kilit tutuluyor
        return {"analiz_edilen": 3, "hatali": 0, "kalan": 0} if len(fotolar) == 1 else \
            {"analiz_edilen": 0, "hatali": 0, "kalan": 5, "hata": "Görsel model: ConnectError"}
    monkeypatch.setattr(fotograf, "analiz_et", foto)

    assert analiz_kuyrugu.durum(session)["risk"] >= 1
    r = analiz_kuyrugu.calistir(session, simdi=SIMDI)
    assert i1.risk["sinif"] == "degisenli" and r["risk"] >= 1
    assert metinler == [(i2.id, "güncel metin")] and r["aciklama"] == 1
    assert fotolar == [i1.id, i2.id] and r["fotograf"] == 3 and r["durdu"] == "Görsel model: ConnectError"
    assert not fotograf.calisiyor_mu() and analiz_kuyrugu.son_calisma is r


def test_metin_modeli_kapaliysa_durur(session, monkeypatch):
    i = ilan_ekle(session, 1, fiyat=1)
    session.add(IlanDetayi(ilan_id=i.id, metin_ozeti="x", alanlar={}, kaynak="kural", durum="tamam", zaman=SIMDI))
    session.add(AciklamaSurumu(ilan_id=i.id, metin_ozeti="a", ham_metin="m", ilk_gorulme=SIMDI, son_gorulme=SIMDI))
    _foto(session, i)
    monkeypatch.setattr(aciklama, "analiz_et", lambda *a, **k: SimpleNamespace(durum="hata", hata="Ollama: ConnectError"))
    monkeypatch.setattr(fotograf, "analiz_et", lambda *a, **k: pytest.fail("fotoğrafa geçmemeli"))
    r = analiz_kuyrugu.calistir(session, simdi=SIMDI)
    assert r["durdu"] == "metin modeli: Ollama: ConnectError" and r["aciklama"] == 0


def test_api(session, monkeypatch):
    _foto(session, ilan_ekle(session, 1, fiyat=1))
    calisan = []
    monkeypatch.setattr(analiz_kuyrugu, "zamanlanmis_calistir", lambda: calisan.append(1))
    app.dependency_overrides[get_session] = lambda: session
    try:
        c = TestClient(app)
        d = c.get("/api/analiz/kuyruk").json()
        assert (d["fotograf_ilan"], d["fotograf"], d["calisiyor"]) == (1, 1, False) and "otomatik" in d
        assert c.post("/api/analiz/kuyruk/calistir").status_code == 202 and calisan == [1]
        fotograf._calisan.add(99)
        assert c.post("/api/analiz/kuyruk/calistir").status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_zamanlayici_isi_ayara_bagli(monkeypatch):
    from apscheduler.schedulers.background import BackgroundScheduler

    from app import zamanlayici
    from app.config import ayarlar
    sch = BackgroundScheduler()
    monkeypatch.setattr(ayarlar, "otomatik_analiz", True)
    zamanlayici.analiz_isini_kur(sch)
    assert sch.get_job(zamanlayici.ANALIZ_ISI).max_instances == 1
    monkeypatch.setattr(ayarlar, "otomatik_analiz", False)
    zamanlayici.analiz_isini_kur(sch)
    assert sch.get_job(zamanlayici.ANALIZ_ISI) is None


def test_durum_yalniz_islenebilirleri_sayar(session):
    from app import risk
    bos = ilan_ekle(session, 1, fiyat=1)  # hasar verisi yok: profil gerekmez
    guncel = ilan_ekle(session, 2, fiyat=1)
    guncel.site_hasar, guncel.risk = {"parcalar": {}}, {"surum": risk.SURUM}
    eski = ilan_ekle(session, 3, fiyat=1)
    eski.risk = {"surum": risk.SURUM - 1}
    metinsiz = ilan_ekle(session, 4, fiyat=1)  # eski analiz, ham metin saklanmadan önce yapılmış
    session.add(IlanDetayi(ilan_id=metinsiz.id, metin_ozeti="x", alanlar={"surum": 1}, kaynak="kural", durum="tamam", zaman=SIMDI))
    session.flush()
    d = analiz_kuyrugu.durum(session)
    assert d["aciklama"] == 0 and analiz_kuyrugu.aciklama_sirasi(session, SIMDI) == []
    assert d["risk"] == 2  # eski profil + detayı olup profili olmayan; verisiz `bos` sayılmaz
    assert bos.risk is None
