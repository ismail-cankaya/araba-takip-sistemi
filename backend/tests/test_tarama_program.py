from datetime import datetime
from zoneinfo import ZoneInfo

from app.tarama.ayarlar import GenelTaramaAyarlari, ProgramSatiri
from app.tarama.program import sessiz_mi, son_planlanan

TZ = "Europe/Istanbul"
IST = ZoneInfo(TZ)


def yerel(y, a, g, s, d=0):
    return datetime(y, a, g, s, d, tzinfo=IST)


def satir(gunler, saat):
    return ProgramSatiri(gunler=gunler, saat=saat, mod="hizli", siteler=["arabam"])


def test_son_planlanan_ayni_gun():
    # 2026-12-07 Pazartesi
    an = son_planlanan(satir([0], "09:00"), yerel(2026, 12, 7, 10, 30), TZ)
    assert an == yerel(2026, 12, 7, 9, 0)
    assert an.utcoffset() is not None


def test_son_planlanan_pencere_disi():
    assert son_planlanan(satir([0], "09:00"), yerel(2026, 12, 7, 23, 0), TZ) is None


def test_son_planlanan_onceki_gun():
    an = son_planlanan(satir([0, 1], "22:00"), yerel(2026, 12, 8, 7, 0), TZ)
    assert an == yerel(2026, 12, 7, 22, 0)


def test_son_planlanan_tam_saatinde():
    an = son_planlanan(satir([0], "09:00"), yerel(2026, 12, 7, 9, 0), TZ)
    assert an == yerel(2026, 12, 7, 9, 0)


def test_son_planlanan_yanlis_gun():
    # Salı satırı, Pazartesi 10:00 → pencere içinde Salı yok
    assert son_planlanan(satir([1], "09:00"), yerel(2026, 12, 7, 10, 0), TZ) is None


def test_sessiz_varsayilan():
    g = GenelTaramaAyarlari()
    assert sessiz_mi(yerel(2026, 12, 7, 3, 0), g, TZ) is True
    assert sessiz_mi(yerel(2026, 12, 7, 7, 0), g, TZ) is False
    assert sessiz_mi(yerel(2026, 12, 7, 23, 59), g, TZ) is False


def test_sessiz_gece_yarisini_asan():
    g = GenelTaramaAyarlari(sessiz_baslangic="23:00", sessiz_bitis="06:00")
    assert sessiz_mi(yerel(2026, 12, 7, 23, 30), g, TZ) is True
    assert sessiz_mi(yerel(2026, 12, 7, 5, 59), g, TZ) is True
    assert sessiz_mi(yerel(2026, 12, 7, 12, 0), g, TZ) is False


def test_sessiz_esit_kapali():
    g = GenelTaramaAyarlari(sessiz_baslangic="03:00", sessiz_bitis="03:00")
    assert sessiz_mi(yerel(2026, 12, 7, 3, 0), g, TZ) is False
    assert sessiz_mi(yerel(2026, 12, 7, 15, 0), g, TZ) is False
