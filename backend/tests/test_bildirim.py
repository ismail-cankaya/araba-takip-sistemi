from datetime import datetime, timedelta, timezone

import httpx

from app import bildirim
from app.config import ayarlar
from app.kayit import YakalamaSonucu
from app.models import Arama, Ilan, Yakalama
from app.web_adresi import web_adresi

SIMDI = datetime(2026, 12, 8, 20, 0, tzinfo=timezone.utc)


def arama() -> Arama:
    return Arama(id=7, ad="LPG ≤500k", filtreler={}, linkler={}, saatler=[], bildirim=True, aktif=True)


def ilan(no: int, fiyat: int = 455000, ilgilenmiyorum: bool = False) -> Ilan:
    return Ilan(id=no, kaynak="arabam", kaynak_ilan_no=str(no), url=f"https://www.arabam.com/ilan/x/{no}",
                model_adi="Renault Clio 1.2 Joy", yil=2014, km=168000, son_fiyat=fiyat, il="Ankara",
                ilgilenmiyorum=ilgilenmiyorum)


def sonuc(yeni=(), dusen=(), ilk=False, okunan=50) -> YakalamaSonucu:
    y = Yakalama(okunan=okunan, durum="tamam")
    return YakalamaSonucu(yakalama=y, yeni_ilanlar=list(yeni), dusenler=list(dusen), ilk_kayit=ilk)


def test_ilk_kayit_ozeti():
    assert bildirim.kayit_ozeti_metni(arama(), sonuc(yeni=[ilan(1)], ilk=True)) == (
        "LPG ≤500k · ilk kayıt: 50 ilan kaydedildi"
    )


def test_degisiklik_yoksa_mesaj_yok():
    assert bildirim.kayit_ozeti_metni(arama(), sonuc()) is None


def test_yeni_ilan_satiri():
    metin = bildirim.kayit_ozeti_metni(arama(), sonuc(yeni=[ilan(1)]))
    assert "1 yeni ilan" in metin
    assert "Renault Clio 1.2 Joy · 2014 · 168.000 km · 455.000 TL · Ankara" in metin
    assert "https://www.arabam.com/ilan/x/1" in metin


def test_on_ilan_sonra_fazlasi():
    metin = bildirim.kayit_ozeti_metni(arama(), sonuc(yeni=[ilan(i) for i in range(13)]))
    assert metin.count("https://www.arabam.com/ilan/") == 10
    assert "ve 3 ilan daha" in metin


def test_ilgilenmiyorum_cikarilir():
    metin = bildirim.kayit_ozeti_metni(arama(), sonuc(yeni=[ilan(1, ilgilenmiyorum=True), ilan(2)]))
    assert "/ilan/x/1" not in metin and "/ilan/x/2" in metin
    assert bildirim.kayit_ozeti_metni(arama(), sonuc(yeni=[ilan(1, ilgilenmiyorum=True)])) is None


def test_dusus_yuzdesi():
    metin = bildirim.kayit_ozeti_metni(arama(), sonuc(dusen=[(ilan(1, 430000), 450000, 430000)]))
    assert "Renault Clio 1.2 Joy: 450.000 → 430.000 TL (%4,4)" in metin


def test_hatirlatma_metni():
    metin = bildirim.hatirlatma_metni(arama(), ["https://www.arabam.com/ikinci-el/otomobil?fuel=LPG"],
                                      SIMDI - timedelta(hours=11), SIMDI)
    assert metin.startswith("LPG ≤500k: bakma zamanı · son kayıt 11 saat önce")
    assert "https://www.arabam.com/ikinci-el/otomobil?fuel=LPG" in metin
    assert f"{web_adresi()}/aramalar/7" in metin
    assert "henüz kayıt yok" in bildirim.hatirlatma_metni(arama(), [], None, SIMDI)


def test_token_yoksa_gondermez(monkeypatch):
    monkeypatch.setattr(ayarlar, "telegram_bot_token", None)
    cagrildi = []
    monkeypatch.setattr(httpx, "post", lambda *a, **k: cagrildi.append(1))
    assert bildirim.gonder("merhaba") is False
    assert cagrildi == []


def test_gonderim_hatasi_yukselmez(monkeypatch):
    monkeypatch.setattr(ayarlar, "telegram_bot_token", "x")
    monkeypatch.setattr(ayarlar, "telegram_chat_id", "1")

    def patla(*a, **k):
        raise httpx.ConnectError("yok")

    monkeypatch.setattr(httpx, "post", patla)
    assert bildirim.gonder("merhaba") is False


def test_mesaj_telegram_sinirini_asmaz():
    dusen = [(ilan(i, 400000), 450000, 400000) for i in range(60)]
    metin = bildirim.kayit_ozeti_metni(arama(), sonuc(yeni=[ilan(100 + i) for i in range(40)], dusen=dusen))
    assert len(metin) <= 4096
    assert "ve 50 ilan daha" in metin  # düşenler de 10 satırla sınırlı


def test_telegram_satirinda_piyasa_farki():
    metin = bildirim.kayit_ozeti_metni(arama(), sonuc(yeni=[ilan(1), ilan(2)]), sapmalar={1: -9.4})
    assert "455.000 TL · Ankara · piyasanın %9 altında" in metin
    assert metin.count("piyasa") == 1
