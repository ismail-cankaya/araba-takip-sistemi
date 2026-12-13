"""Ertelenmiş küçük sorunların düzeltmeleri."""
from datetime import date, timedelta

import httpx

from app import aciklama, bildirim, ozet, piyasa, push, rapor
from app.config import ayarlar
from app.models import RaporAnalizi
from tests.test_ozet import ornek_veri
from tests.yardimci import SIMDI, ilan_ekle, sentetik_fiyat

EKSPERTIZ = "Kaput: boyalı. Sol ön çamurluk: değişen. Km: 120.000. Not: genel durumu iyi."


def islem_izleyen_ollama(session, durumlar, icerik):
    """Ollama'ya istek gittiği anda veritabanı işleminin açık olup olmadığını kaydeder."""
    def isle(istek):
        durumlar.append(session.in_transaction())
        return httpx.Response(200, json={"message": {"role": "assistant", "content": icerik}})
    return httpx.Client(transport=httpx.MockTransport(isle))


def test_aciklama_modeli_beklerken_islem_acik_kalmaz(session, monkeypatch):
    i = ilan_ekle(session, 1, fiyat=1)
    durumlar = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: islem_izleyen_ollama(session, durumlar, "{}"))
    aciklama.analiz_et(session, i, "Araç temiz, tramer kaydı 12.000 TL, değişen yok.")
    assert durumlar == [False, False]  # analiz ve özet çağrısı


def test_rapor_modeli_beklerken_islem_acik_kalmaz(session, monkeypatch):
    i = ilan_ekle(session, 1, fiyat=1)
    durumlar = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: islem_izleyen_ollama(session, durumlar, "{}"))
    rapor.analiz_et(session, i, "ekspertiz", EKSPERTIZ)
    assert durumlar == [False]


def test_ozet_yorumu_beklerken_islem_acik_kalmaz(session, monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", None)
    ornek_veri(session)
    durumlar = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi",
                        lambda: islem_izleyen_ollama(session, durumlar, '{"yorum": "Clio\'ya bakın."}'))
    o = ozet.olustur(session, date(2026, 12, 9), SIMDI, gonder=False)
    assert durumlar == [False] and o.yorum == "Clio'ya bakın."


def test_basarisiz_rapor_yinelenmez(session, monkeypatch):
    i = ilan_ekle(session, 1, fiyat=1)
    from tests.test_aciklama import ollama_sahte
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    rapor.analiz_et(session, i, "ekspertiz", EKSPERTIZ)
    rapor.analiz_et(session, i, "ekspertiz", EKSPERTIZ)
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    r = rapor.analiz_et(session, i, "ekspertiz", EKSPERTIZ)
    satirlar = session.query(RaporAnalizi).filter_by(ilan_id=i.id).all()
    assert len(satirlar) == 1 and satirlar[0].id == r.id and r.durum == "tamam"


def test_kayit_pushu_kapatilabilir(monkeypatch):
    gonderilen = []
    monkeypatch.setattr(bildirim, "_telegram", lambda m: True)
    monkeypatch.setattr(push, "gonder", lambda s, b, g, url="/ilanlar": gonderilen.append(b) or 1)
    monkeypatch.setattr(ayarlar, "kayit_push", False)
    assert bildirim.kayit_bildirimi_gonder("Clio\n1 yeni ilan") is True
    assert gonderilen == []
    monkeypatch.setattr(ayarlar, "kayit_push", True)

    class Sahte:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def commit(self):
            pass
    monkeypatch.setattr(bildirim, "SessionLocal", Sahte)
    bildirim.kayit_bildirimi_gonder("Clio\n1 yeni ilan")
    assert gonderilen == ["Clio"]


def test_ozet_yuzde_ve_tl_kucuk_olsa_da_denetlenir(session):
    g = ozet.yorum_girdisi(ornek_veri(session))
    assert ozet.sayilar_tutarli("2 ilana bakın.", g)
    assert not ozet.sayilar_tutarli("Fiyat %5 düşebilir.", g)
    assert not ozet.sayilar_tutarli("5 bin TL pazarlık yapın.", g)


def test_egilim_bilesim_degisimine_kanmaz(session):
    """Fiyatlar sabit, ama sonraki haftalarda daha yeni araçlar yayında: ham medyan yükselir, düzeltilmiş endeks yatay."""
    pazartesi = SIMDI.date() - timedelta(days=SIMDI.weekday())
    no = 1
    for n in range(8):
        hafta = pazartesi - timedelta(weeks=7 - n)
        an = SIMDI.replace(year=hafta.year, month=hafta.month, day=hafta.day) + timedelta(days=1)
        for k in range(6):
            yil, km = 2010 + n, 100000 + k * 20000
            ilan_ekle(session, no, fiyat=sentetik_fiyat(yil, km), yil=yil, km=km, ilk=an, gorulme=an)
            no += 1
    o = piyasa.ozet(session, "renault", "clio", SIMDI)
    assert o["haftalik"][-1]["medyan"] > o["haftalik"][0]["medyan"] * 1.5
    assert o["egilim"]["durum"] == "yatay"
    assert "Yıl ve km" in o["egilim"]["yorum"]
