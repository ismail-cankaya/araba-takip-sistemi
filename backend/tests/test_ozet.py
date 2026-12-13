from datetime import date, datetime, timedelta, timezone

from app import ozet
from sqlalchemy import func, select

from app.models import Arama, Degerleme, IlanDetayi, Yakalama
from tests.yardimci import SIMDI, ilan_ekle

GUN = date(2026, 12, 9)  # SIMDI = 9 Aralık 15:00 (İstanbul)
DUN = SIMDI - timedelta(days=1)


def arama_ekle(session, ad="Clio"):
    a = Arama(ad=ad, filtreler={}, linkler={}, saatler=[])
    session.add(a)
    session.flush()
    return a


def yakalama_ekle(session, arama, zaman=SIMDI, durum="tamam"):
    session.add(Yakalama(arama_id=arama.id, kaynak="arabam", sayfa_url="https://www.arabam.com/x", okunan=20,
                         durum=durum, zaman=zaman))
    session.flush()


def sapma_ekle(session, ilan, sapma):
    adil = round(ilan.son_fiyat / (1 + sapma / 100))
    session.add(Degerleme(ilan_id=ilan.id, adil_deger=adil, alt=adil - 1, ust=adil + 1, sapma_yuzde=sapma,
                          orneklem=40, zaman=SIMDI))
    session.flush()


def detay_ekle(session, ilan, **alanlar):
    session.add(IlanDetayi(ilan_id=ilan.id, metin_ozeti="x" * 64, alanlar=alanlar, kaynak="kural", durum="tamam",
                           zaman=SIMDI))
    session.flush()


def test_topla_yeni_firsat_dusen(session):
    a = arama_ekle(session, "Clio")
    yakalama_ekle(session, a)
    yakalama_ekle(session, a, durum="hata")
    yeni1 = ilan_ekle(session, 1, fiyat=500000)
    ilan_ekle(session, 2, fiyat=510000)
    eski = ilan_ekle(session, 3, fiyat=450000, ilk=DUN - timedelta(days=10),
                     fiyatlar=[(DUN - timedelta(days=10), 480000), (SIMDI, 450000)])
    sapma_ekle(session, yeni1, -12.0)
    sapma_ekle(session, eski, -5.0)

    v = ozet.topla(session, GUN, SIMDI)

    assert v["gun"] == "2026-12-09"
    assert v["kayit"] == {"adet": 1, "aramalar": ["Clio"]}
    assert v["yeni"] == 2
    assert v["firsat_sayisi"] == 1 and [f["id"] for f in v["firsatlar"]] == [yeni1.id]
    assert v["firsatlar"][0]["sapma"] == -12.0 and v["firsatlar"][0]["yeni"] is True
    assert v["dusen_sayisi"] == 1
    d = v["dusenler"][0]
    assert d["id"] == eski.id and d["eski"] == 480000 and d["fiyat"] == 450000 and d["dusus_yuzde"] == 6.2


def test_ilgilenmiyorum_haric(session):
    a = arama_ekle(session)
    yakalama_ekle(session, a)
    i = ilan_ekle(session, 1, fiyat=400000, ilgilenmiyorum=True, ilk=DUN - timedelta(days=3),
                  fiyatlar=[(DUN - timedelta(days=3), 420000), (SIMDI, 400000)])
    sapma_ekle(session, i, -20.0)
    v = ozet.topla(session, GUN, SIMDI)
    assert v["firsat_sayisi"] == 0 and v["dusen_sayisi"] == 0


def test_yerel_gun_siniri(session):
    # 8 Aralık 22:00 UTC = 9 Aralık 01:00 İstanbul (bugün); 20:00 UTC = 8 Aralık 23:00 (dün)
    a = arama_ekle(session)
    yakalama_ekle(session, a, zaman=datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc))
    yakalama_ekle(session, a, zaman=datetime(2026, 12, 8, 20, 0, tzinfo=timezone.utc))
    ilan_ekle(session, 1, fiyat=1, gorulme=datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc))
    ilan_ekle(session, 2, fiyat=1, gorulme=datetime(2026, 12, 8, 20, 0, tzinfo=timezone.utc))
    v = ozet.topla(session, GUN, SIMDI)
    assert v["kayit"]["adet"] == 1 and v["yeni"] == 1


def test_uyarilar(session):
    a = arama_ekle(session)
    yakalama_ekle(session, a)
    okunmamis = ilan_ekle(session, 1, fiyat=300000)
    tramersiz = ilan_ekle(session, 2, fiyat=300000)
    hasarli = ilan_ekle(session, 3, fiyat=300000)
    eksik = ilan_ekle(session, 4, fiyat=300000, detay_zamani=None)
    for i, s in ((okunmamis, -9.0), (tramersiz, -10.0), (hasarli, -18.0), (eksik, -8.5)):
        sapma_ekle(session, i, s)
    detay_ekle(session, tramersiz, hasar_kaydi=None, tramer_tutari=None)
    detay_ekle(session, hasarli, hasar_kaydi=True, tramer_tutari=42000, agir_hasar=True,
               degisen_parcalar=["kaput", "sol ön çamurluk"])
    v = ozet.topla(session, GUN, SIMDI)
    u = {f["id"]: f["uyarilar"] for f in v["firsatlar"]}
    assert [f["id"] for f in v["firsatlar"]] == [hasarli.id, tramersiz.id, okunmamis.id, eksik.id]
    assert u[okunmamis.id] == ["açıklama okunmadı"]
    assert u[eksik.id] == ["detay eksik, hasar bilinmiyor"]
    assert u[tramersiz.id] == ["tramer bilgisi yok, sorun"]
    assert u[hasarli.id] == ["ağır hasar kaydı", "42.000 TL tramer", "değişen: kaput, sol ön çamurluk",
                             "piyasanın çok altında, nedenini sorun"]


def test_metin_linkli(session):
    a = arama_ekle(session, "Clio")
    yakalama_ekle(session, a)
    i = ilan_ekle(session, 1, fiyat=500000, yil=2016, km=98000)
    sapma_ekle(session, i, -9.4)
    eski = ilan_ekle(session, 2, fiyat=450000, ilk=DUN - timedelta(days=10),
                     fiyatlar=[(DUN - timedelta(days=10), 480000), (SIMDI, 450000)])
    m = ozet.metin(ozet.topla(session, GUN, SIMDI), "Önce Clio'ya bakın.")
    satirlar = m.split("\n")
    assert satirlar[0] == "Günlük özet · 9 Aralık"
    assert satirlar[1] == "1 kayıt (Clio) · 1 yeni ilan · 1 fiyat düşüşü"
    assert "Piyasanın altında (1):" in m
    assert "- Renault Clio 2016 · 98.000 km · 500.000 TL · piyasanın %9 altında · açıklama okunmadı" in m
    assert f"/ilanlar/{i.id}" in m and "arabam.com" not in m
    assert "Fiyatı düşenler (1):" in m
    assert "- Renault Clio 2014: 480.000 → 450.000 TL (%6,2)" in m
    assert f"/ilanlar/{eski.id}" in m
    assert m.endswith("Yorum: Önce Clio'ya bakın.")


def test_bos_gun(session):
    v = ozet.topla(session, GUN, SIMDI)
    assert v["kayit"]["adet"] == 0
    assert ozet.metin(v, None) == "Günlük özet · 9 Aralık\nBugün kayıt yapılmadı."


# --- Task 2: model yorumu ---
import json  # noqa: E402

import pytest  # noqa: E402

from app import aciklama, ai  # noqa: E402
from app.config import ayarlar  # noqa: E402
from tests.test_aciklama import ollama_sahte  # noqa: E402


def ornek_veri(session):
    a = arama_ekle(session, "Clio")
    yakalama_ekle(session, a)
    i = ilan_ekle(session, 1, fiyat=500000, yil=2016, km=98000)
    sapma_ekle(session, i, -9.4)
    return ozet.topla(session, GUN, SIMDI)


def test_sayilar_tutarli(session):
    g = ozet.yorum_girdisi(ornek_veri(session))
    assert ozet.sayilar_tutarli("2016 Clio 98.000 km'de, 500.000 TL ile piyasanın %9 altında.", g)
    assert ozet.sayilar_tutarli("Piyasanın %9,4 altındaki Clio'ya bugün bakın.", g)
    assert ozet.sayilar_tutarli("Tek fırsat var, iki ilanı karşılaştırın.", g)
    assert not ozet.sayilar_tutarli("Clio 450.000 TL'ye inebilir.", g)
    assert not ozet.sayilar_tutarli("Fiyat %25 düşük.", g)


def test_yorum_girdisinde_link_yok(session):
    g = ozet.yorum_girdisi(ornek_veri(session))
    metin = json.dumps(g, ensure_ascii=False)
    assert "http" not in metin and '"id"' not in metin
    assert g["piyasanin_altinda"][0]["arac"] == "Renault Clio"
    assert g["piyasanin_altinda"][0]["piyasa_degerine_gore_yuzde"] == -9.4


@pytest.fixture
def anahtarsiz(monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", None)


def test_yorum_ollama(session, monkeypatch, anahtarsiz):
    cagrilar = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi",
                        lambda: ollama_sahte({"yorum": "Önce %9 altındaki Clio'yu arayın."}, cagrilar=cagrilar))
    yorum, kaynak = ozet.yorum_uret(ornek_veri(session))
    assert yorum == "Önce %9 altındaki Clio'yu arayın."
    assert kaynak == f"ollama:{ayarlar.ollama_model}"
    assert "http" not in cagrilar[0]["messages"][1]["content"]


def test_yorum_uydurma_sayi_atilir(session, monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi",
                        lambda: ollama_sahte({"yorum": "Clio 420.000 TL'ye iner."}))
    yorum, kaynak = ozet.yorum_uret(ornek_veri(session))
    assert yorum is None and kaynak == f"ollama:{ayarlar.ollama_model} (sayı tutmadı, atıldı)"


def test_yorum_ollama_hatasi_none(session, monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    assert ozet.yorum_uret(ornek_veri(session)) == (None, None)


def test_yorum_bulut_once(session, monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", "k")
    monkeypatch.setattr(ai, "json_iste", lambda s, k, sema: {"yorum": "Clio'yu bugün arayın."})
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: pytest.fail("Ollama çağrılmamalı"))
    assert ozet.yorum_uret(ornek_veri(session)) == ("Clio'yu bugün arayın.", f"bulut:{ayarlar.anthropic_model}")


def test_yorum_bulut_hatasinda_ollama(session, monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", "k")

    def patla(*_):
        raise ai.AiHatasi("x")
    monkeypatch.setattr(ai, "json_iste", patla)
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({"yorum": "Clio'ya bakın."}))
    assert ozet.yorum_uret(ornek_veri(session))[0] == "Clio'ya bakın."


def test_yorum_bos_gunde_cagrilmaz(session, monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: pytest.fail("çağrılmamalı"))
    assert ozet.yorum_uret(ozet.topla(session, GUN, SIMDI)) == (None, None)


# --- Task 3: kaydetme, zamanlama, API ---
from apscheduler.schedulers.background import BackgroundScheduler  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import bildirim, zamanlayici  # noqa: E402
from app.db import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import GunlukOzet  # noqa: E402


@pytest.fixture
def gonderilenler(monkeypatch, anahtarsiz):
    liste = []
    monkeypatch.setattr(bildirim, "gonder", lambda metin, session=None: liste.append(metin) or True)
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    return liste


def test_olustur_gonderir_ve_tek_satir(session, gonderilenler):
    ornek_veri(session)
    o = ozet.olustur(session, GUN, SIMDI, gonder=True)
    assert o.gonderildi is True and gonderilenler == [o.metin]
    assert o.metin.startswith("Günlük özet · 9 Aralık") and o.yorum is None
    ozet.olustur(session, GUN, SIMDI, gonder=False)
    assert session.scalar(select(func.count()).select_from(GunlukOzet)) == 1
    assert session.get(GunlukOzet, GUN).gonderildi is True  # yeniden oluşturmak gönderim bilgisini silmez


def test_kayit_yoksa_gonderilmez(session, gonderilenler):
    o = ozet.olustur(session, GUN, SIMDI, gonder=True)
    assert gonderilenler == [] and o.gonderildi is False
    assert o.metin.endswith("Bugün kayıt yapılmadı.")


def test_api_liste_ve_olustur(session, gonderilenler, monkeypatch):
    from app.api import ozetler

    class SabitSaat(datetime):
        @classmethod
        def now(cls, tz=None):
            return SIMDI

    monkeypatch.setattr(ozetler, "datetime", SabitSaat)  # örnek veri SIMDI gününde; gerçek saate bağlı kalmasın
    app.dependency_overrides[get_session] = lambda: session
    try:
        c = TestClient(app)
        ornek_veri(session)
        r = c.post("/api/ozetler", json={"gonder": False})
        assert r.status_code == 200
        assert r.json()["metin"].startswith("Günlük özet") and gonderilenler == []
        liste = c.get("/api/ozetler").json()
        assert len(liste) == 1 and liste[0]["veri"]["firsat_sayisi"] == 1
    finally:
        app.dependency_overrides.clear()


def test_zamanlayici_isi(monkeypatch):
    sch = BackgroundScheduler(timezone="Europe/Istanbul")
    monkeypatch.setattr(ayarlar, "gunluk_ozet_saati", "21:30")
    zamanlayici.ozet_isini_kur(sch)
    is_ = sch.get_job("gunluk-ozet")
    assert is_ is not None and str(is_.trigger.fields[5]) == "21" and str(is_.trigger.fields[6]) == "30"
    monkeypatch.setattr(ayarlar, "gunluk_ozet_saati", "")
    zamanlayici.ozet_isini_kur(sch)
    assert sch.get_job("gunluk-ozet") is None
