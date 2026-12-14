from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.models import Arama, TaramaIsi
from app.tarama.ayarlar import oturum_yaz
from app.zamanlayici import hatirlatmalari_yenile, tarama_islerini_yenile
from tests.test_api import arama_id, istemci  # noqa: F401


def _is(session, arama_id, durum, site="arabam", **diger):
    i = TaramaIsi(arama_id=arama_id, site=site, mod="hizli", tetikleyen="elle", durum=durum,
                  planlanan=datetime.now(timezone.utc), **diger)
    session.add(i)
    session.flush()
    return i


def test_elle_tarama_ekler(istemci, arama_id):
    r = istemci.post("/api/taramalar", json={"arama_id": arama_id, "mod": "hizli",
                                             "siteler": ["arabam", "sahibinden"]})
    assert r.status_code == 200, r.text
    isler = r.json()
    assert [(i["site"], i["durum"], i["tetikleyen"]) for i in isler] == [
        ("arabam", "bekliyor", "elle"), ("sahibinden", "bekliyor", "elle")]
    liste = istemci.get("/api/taramalar").json()
    assert len(liste) == 2 and liste[0]["arama_adi"] == "LPG ≤500k"


def test_elle_tarama_aralik_409(istemci, arama_id, session):
    _is(session, arama_id, "bitti", bitis=datetime.now(timezone.utc) - timedelta(hours=1))
    r = istemci.post("/api/taramalar", json={"arama_id": arama_id, "mod": "hizli", "siteler": ["arabam"]})
    assert r.status_code == 409
    assert r.json()["zorla_gerekli"] is True
    r = istemci.post("/api/taramalar", json={"arama_id": arama_id, "mod": "hizli", "siteler": ["arabam"],
                                             "zorla": True})
    assert r.status_code == 200


def test_elle_tarama_cift_409(istemci, arama_id, session):
    _is(session, arama_id, "bekliyor")
    r = istemci.post("/api/taramalar", json={"arama_id": arama_id, "mod": "hizli", "siteler": ["arabam"]})
    assert r.status_code == 409
    assert r.json()["zorla_gerekli"] is False


def test_iptal_bekleyen_ve_calisan(istemci, arama_id, session):
    b = _is(session, arama_id, "bekliyor")
    c = _is(session, arama_id, "calisiyor", site="sahibinden")
    assert istemci.post(f"/api/taramalar/{b.id}/iptal").json()["durum"] == "iptal"
    r = istemci.post(f"/api/taramalar/{c.id}/iptal").json()
    assert r["durum"] == "calisiyor" and r["iptal_istendi"] is True


def test_devam_yalniz_bekleyen_iste(istemci, arama_id, session):
    b = _is(session, arama_id, "bekliyor")
    assert istemci.post(f"/api/taramalar/{b.id}/devam").status_code == 409
    k = _is(session, arama_id, "kullanici_bekleniyor", site="sahibinden")
    assert istemci.post(f"/api/taramalar/{k.id}/devam").json()["devam_istendi"] is True


def test_giris_isi(istemci):
    r = istemci.post("/api/taramalar/giris")
    assert r.status_code == 200
    assert (r.json()["mod"], r.json()["site"], r.json()["arama_id"]) == ("giris", "sahibinden", None)


def test_ayarlar_put_get(istemci):
    a = istemci.get("/api/taramalar/ayarlar").json()
    assert a["gunluk_sayfa"] == 40
    r = istemci.put("/api/taramalar/ayarlar", json={**a, "gunluk_sayfa": 12})
    assert r.status_code == 200
    assert istemci.get("/api/taramalar/ayarlar").json()["gunluk_sayfa"] == 12
    assert istemci.put("/api/taramalar/ayarlar", json={**a, "sayfa_bekleme": [40, 20]}).status_code == 422


def test_oturum_sifre_dondurmez(istemci, session):
    oturum_yaz(session, "sahibinden", son_giris="2026-12-09T10:00:00+00:00", basarisiz=False)
    j = istemci.get("/api/taramalar/oturum").json()
    assert j["sahibinden"]["son_giris"] == "2026-12-09T10:00:00+00:00"
    assert "sifre" not in str(j) and "eposta" not in str(j)
    assert set(j["sahibinden"]) >= {"bilgiler_var"}


def _arama(no, **diger):
    a = Arama(id=no, ad=f"A{no}", filtreler={}, linkler={}, saatler=["09:00"], bildirim=True, aktif=True)
    for k, v in diger.items():
        setattr(a, k, v)
    return a


PROGRAM = [{"gunler": [0, 1, 2, 3, 4], "saat": "09:00", "mod": "hizli", "siteler": ["arabam"]},
           {"gunler": [5], "saat": "11:30", "mod": "detayli", "siteler": ["arabam", "sahibinden"]}]


def test_tarama_islerini_yenile():
    sch = BackgroundScheduler(timezone="Europe/Istanbul")
    isler = tarama_islerini_yenile(sch, [_arama(1, otomatik=True, program=PROGRAM), _arama(2, program=PROGRAM)])
    assert sorted(isler) == ["tarama-1-0", "tarama-1-1"]
    tetik = str(sch.get_job("tarama-1-1").trigger)
    assert "day_of_week='sat'" in tetik and "hour='11'" in tetik and "minute='30'" in tetik
    assert "day_of_week='mon,tue,wed,thu,fri'" in str(sch.get_job("tarama-1-0").trigger)
    assert tarama_islerini_yenile(sch, []) == []
    assert sch.get_jobs() == []


def test_otomatik_aramada_hatirlatma_yok():
    sch = BackgroundScheduler(timezone="Europe/Istanbul")
    assert hatirlatmalari_yenile(sch, [_arama(1, otomatik=True, program=PROGRAM)]) == []


def test_elle_tarama_kapali_siteyi_atlar(istemci, arama_id):
    a = istemci.get("/api/taramalar/ayarlar").json()
    istemci.put("/api/taramalar/ayarlar", json={**a, "siteler": {"arabam": True, "sahibinden": False}})
    r = istemci.post("/api/taramalar", json={"arama_id": arama_id, "mod": "hizli", "siteler": ["arabam", "sahibinden"]})
    assert r.status_code == 200, r.text
    assert [i["site"] for i in r.json()] == ["arabam"]
    r = istemci.post("/api/taramalar", json={"arama_id": arama_id, "mod": "hizli", "siteler": ["sahibinden"]})
    assert r.status_code == 409


def _ilan(session, no, arama_id, detay_zamani=None, kaynak="arabam", gun_once=1):
    from app.models import AramaIlan, Ilan
    simdi = datetime.now(timezone.utc)
    i = Ilan(kaynak=kaynak, kaynak_ilan_no=str(no), url=f"https://x/{no}", ilk_gorulme=simdi - timedelta(days=gun_once),
             son_gorulme=simdi - timedelta(days=gun_once), son_fiyat=400000, detay_zamani=detay_zamani)
    session.add(i)
    session.flush()
    session.add(AramaIlan(arama_id=arama_id, ilan_id=i.id, ilk_eslesme=simdi))
    session.flush()
    return i


def test_eksik_detay_sayilari(istemci, arama_id, session):
    _ilan(session, 1, arama_id)
    _ilan(session, 2, arama_id)
    _ilan(session, 3, arama_id, detay_zamani=datetime.now(timezone.utc))
    _ilan(session, 4, arama_id, kaynak="sahibinden")
    _ilan(session, 5, arama_id, gun_once=30)  # kalkmış: sayılmaz
    r = istemci.get("/api/taramalar/eksik")
    assert r.status_code == 200, r.text
    assert sorted((x["site"], x["adet"]) for x in r.json() if x["arama_id"] == arama_id) == [
        ("arabam", 2), ("sahibinden", 1)]


def test_eksik_detay_isi_aralik_kuralina_takilmaz(istemci, arama_id, session):
    _is(session, arama_id, "bitti", bitis=datetime.now(timezone.utc))
    r = istemci.post("/api/taramalar", json={"arama_id": arama_id, "mod": "eksik", "siteler": ["arabam"]})
    assert r.status_code == 200, r.text
    assert r.json()[0]["mod"] == "eksik"
