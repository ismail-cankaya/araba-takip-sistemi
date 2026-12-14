from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.db import get_session
from app.main import app
from app import rozetler
from app.models import Arac, Arama, Degerleme, IlanDetayi, TaramaIsi
from tests.test_api import _uc_ilan
from tests.yardimci import ilan_ekle


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_panel_sayilar(istemci, session):
    _uc_ilan(session)
    simdi = datetime.now(timezone.utc)
    ilan_ekle(session, 4, fiyat=350000, ilk=simdi, gorulme=simdi, ilgilenmiyorum=True)
    p = istemci.get("/api/panel").json()
    assert p["yeni_sayisi"] == 1 and p["dusen_sayisi"] == 1 and p["firsat_sayisi"] == 0
    assert p["firsatlar"] == [] and p["son_taramalar"] == [] and p["eksik_detay_sayisi"] == 0
    assert p["aktif_tarama"] is None and p["sonraki_tarama"] is None


HASARSIZ = {"parcalar": {}, "boyasiz": True, "degisensiz": True, "tramer": 0, "cakismalar": []}


def _firsat(session, no, sapma, **diger):
    simdi = datetime.now(timezone.utc)
    i = ilan_ekle(session, no, fiyat=400000, ilk=simdi, gorulme=simdi, **{"hasar": HASARSIZ, **diger})
    session.add(Degerleme(ilan_id=i.id, adil_deger=1, alt=1, ust=1, sapma_yuzde=sapma, orneklem=30, zaman=simdi))
    session.flush()
    return i


def test_panel_firsatlar(istemci, session):
    simdi = datetime.now(timezone.utc)
    arac = Arac(olusturma=simdi)
    session.add(arac)
    session.flush()
    iyi = _firsat(session, 1, -20.0, arac_id=arac.id)
    _firsat(session, 2, -25.0, arac_id=arac.id, kaynak="sahibinden")  # aynı araç: daha ucuz olan kalır
    orta = _firsat(session, 3, -10.0, km=50000, hasar={"parcalar": {"kaput": "degisen", "tavan": "boyali"}, "tramer": 12500,
                                             "cakismalar": ["Kaput: sitede boyalı, açıklamada değişen"]})
    session.add(IlanDetayi(ilan_id=orta.id, metin_ozeti="x", alanlar={}, kaynak="kural", durum="tamam", zaman=simdi,
                           bulgular=[{"tur": "kullanim", "deger": "taksi", "alinti": "taksiden çıkma", "ton": "dikkat"}]))
    _firsat(session, 4, -30.0, detay_zamani=None)  # detayı eksik
    _firsat(session, 5, -30.0, hasar=None)  # hasar bilinmiyor
    _firsat(session, 6, -30.0, hasar={"parcalar": {}, "boyasiz": False, "degisensiz": False})  # parça durumu yok
    _firsat(session, 7, -5.0)  # fırsat değil
    _firsat(session, 8, -12.0, km=99000)  # eşleşmemiş ikiz: no 9 ile her özelliği aynı
    _firsat(session, 9, -11.0, km=99000)
    p = istemci.get("/api/panel").json()
    f = p["firsatlar"]
    assert [x["kaynak_ilan_no"] for x in f] == ["2", "8", "3"] and iyi.id not in [x["id"] for x in f]
    assert [r["metin"] for r in f[0]["rozetler"]] == ["Boyasız, değişensiz", "Tramersiz"]
    assert [r["tur"] for r in f[2]["rozetler"]] == ["kullanim", "degisen", "boyali", "tramer", "celiski"]
    assert f[2]["rozetler"][0] == {"tur": "kullanim", "metin": "Taksi çıkması", "ton": "kotu", "aciklama": "taksiden çıkma"}
    assert f[2]["rozetler"][3]["metin"] == "Tramer 12.500 ₺"
    assert p["eksik_detay_sayisi"] == 1


def test_rozetler_bilinmeyen():
    assert rozetler.rozetler(None, None) == [] and not rozetler.hasar_biliniyor(None)
    assert rozetler.rozetler({"agir_hasar": True}, [])[0]["tur"] == "agir_hasar"


def test_panel_son_taramalar(istemci, session):
    a = Arama(ad="Clio", filtreler={}, linkler={}, saatler=[])
    session.add(a)
    session.flush()
    simdi = datetime.now(timezone.utc)
    for n, durum in enumerate(["bitti", "hata", "bitti", "bitti", "iptal", "bitti", "calisiyor"]):
        session.add(TaramaIsi(arama_id=a.id, site="arabam", mod="hizli", tetikleyen="elle", durum=durum,
                              planlanan=simdi, bitis=None if durum == "calisiyor" else simdi.replace(minute=n)))
    session.flush()
    son = istemci.get("/api/panel").json()["son_taramalar"]
    assert len(son) == 5 and "calisiyor" not in {s["durum"] for s in son}
    assert [s["bitis"] for s in son] == sorted((s["bitis"] for s in son), reverse=True)


def test_panel_aktif_tarama(istemci, session):
    a = Arama(ad="Clio", filtreler={}, linkler={}, saatler=[])
    session.add(a)
    session.flush()
    i = TaramaIsi(arama_id=a.id, site="arabam", mod="hizli", tetikleyen="elle", durum="calisiyor",
                  planlanan=datetime.now(timezone.utc))
    session.add(i)
    session.flush()
    p = istemci.get("/api/panel").json()
    assert p["aktif_tarama"]["id"] == i.id and p["aktif_tarama"]["arama_adi"] == "Clio"
    i.durum = "bitti"
    session.flush()
    assert istemci.get("/api/panel").json()["aktif_tarama"] is None


def test_panel_sonraki_tarama(istemci, session):
    satir = {"gunler": [0, 1, 2, 3, 4, 5, 6], "saat": "09:00", "mod": "hizli", "siteler": ["arabam"]}
    session.add(Arama(ad="Kapalı", filtreler={}, linkler={}, saatler=[], otomatik=False, program=[satir]))
    session.flush()
    assert istemci.get("/api/panel").json()["sonraki_tarama"] is None
    session.add(Arama(ad="Egea", filtreler={}, linkler={}, saatler=[], otomatik=True, aktif=True,
                      program=[satir, {**satir, "saat": "21:30", "mod": "detayli"}]))
    session.flush()
    s = istemci.get("/api/panel").json()["sonraki_tarama"]
    assert s["arama_adi"] == "Egea" and s["mod"] in ("hizli", "detayli")
    assert datetime.fromisoformat(s["zaman"]) > datetime.now(timezone.utc)


def test_panel_rozetleri_risk_profilinden(istemci, session):
    """Profil varsa: ekspertizden gelen değişen ve kötü notlar rozetlenir; eski birleşik hasar yok sayılır."""
    from app import risk
    from app.hasar import PARCALAR
    i = _firsat(session, 1, -20.0)  # eski hasar: hasarsız
    profil = risk.hesapla({"parcalar": {p: "orijinal" for p in PARCALAR}, "tramer": 0}, {}, [],
                          [{"okunabilir": True, "parcalar": {"kaput": "degisen"}}], [])
    profil["notlar"] = [{"tur": "airbag", "deger": "acmis", "alinti": "airbag açmış", "ton": "kotu"}]
    i.risk = profil
    session.flush()
    r = istemci.get("/api/panel").json()["firsatlar"][0]["rozetler"]
    assert [x["tur"] for x in r] == ["airbag", "degisen", "tramer", "belge", "celiski"]
    assert r[1]["metin"] == "1 değişen" and r[0]["aciklama"] == "airbag açmış"
