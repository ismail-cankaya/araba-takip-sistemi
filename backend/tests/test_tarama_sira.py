from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from app.models import Arama, TaramaIsi
from app.tarama import sira
from app.tarama.ayarlar import GenelTaramaAyarlari, genel_yaz

TZ = "Europe/Istanbul"
IST = ZoneInfo(TZ)
# 2026-12-07 Pazartesi 10:00 yerel
SIMDI = datetime(2026, 12, 7, 10, 0, tzinfo=IST)


@pytest.fixture
def arama(session):
    a = Arama(ad="Test", filtreler={}, linkler={}, saatler=[], bildirim=True, aktif=True, otomatik=True,
              program=[{"gunler": [0, 1, 2, 3, 4, 5, 6], "saat": "09:00", "mod": "hizli", "siteler": ["arabam"]}],
              tarama_ayarlari={})
    session.add(a)
    session.flush()
    return a


def is_yap(session, arama, site="arabam", durum="bitti", planlanan=SIMDI, **diger):
    i = TaramaIsi(arama_id=arama.id if arama else None, site=site, mod=diger.pop("mod", "hizli"),
                  tetikleyen="elle", durum=durum, planlanan=planlanan, **diger)
    session.add(i)
    session.flush()
    return i


def test_ayni_arama_site_icin_cift_is_eklenmez(session, arama):
    sira.is_ekle(session, arama, "arabam", "hizli", "elle", SIMDI)
    with pytest.raises(sira.EklenemezHatasi):
        sira.is_ekle(session, arama, "arabam", "detayli", "program", SIMDI)
    i = sira.is_ekle(session, arama, "sahibinden", "hizli", "elle", SIMDI)
    assert i.durum == "bekliyor" and i.site == "sahibinden"


def test_kapali_site_eklenmez(session, arama):
    genel_yaz(session, GenelTaramaAyarlari(siteler={"arabam": True, "sahibinden": False}))
    with pytest.raises(sira.EklenemezHatasi):
        sira.is_ekle(session, arama, "sahibinden", "hizli", "elle", SIMDI)


def test_aramaya_ozel_site_ayari_geneli_ezer(session, arama):
    genel_yaz(session, GenelTaramaAyarlari(siteler={"arabam": True, "sahibinden": False}))
    arama.tarama_ayarlari = {"ozel": {"siteler": {"sahibinden": True, "arabam": False}}}
    assert sira.is_ekle(session, arama, "sahibinden", "hizli", "elle", SIMDI).site == "sahibinden"
    with pytest.raises(sira.EklenemezHatasi, match="bu aramanın ayarlarında"):
        sira.is_ekle(session, arama, "arabam", "hizli", "elle", SIMDI)


def test_aramaya_ozel_sessiz_saat_ve_aralik(session, arama):
    arama.tarama_ayarlari = {"ozel": {"sessiz_baslangic": "00:00", "sessiz_bitis": "00:00",
                                      "en_az_aralik_saat": 0.5}}
    gece = datetime(2026, 12, 7, 3, 0, tzinfo=IST)
    is_yap(session, arama, bitis=gece - timedelta(hours=1))
    assert sira.is_ekle(session, arama, "arabam", "hizli", "program", gece).tetikleyen == "program"


def test_sessiz_saatte_program_eklenmez_elle_eklenir(session, arama):
    gece = datetime(2026, 12, 7, 3, 0, tzinfo=IST)
    with pytest.raises(sira.EklenemezHatasi):
        sira.is_ekle(session, arama, "arabam", "hizli", "program", gece)
    assert sira.is_ekle(session, arama, "arabam", "hizli", "elle", gece).tetikleyen == "elle"


def test_en_az_aralik(session, arama):
    is_yap(session, arama, bitis=SIMDI - timedelta(hours=1))
    with pytest.raises(sira.AralikHatasi):
        sira.is_ekle(session, arama, "arabam", "hizli", "elle", SIMDI)
    assert sira.is_ekle(session, arama, "arabam", "hizli", "elle", SIMDI, zorla=True)


def test_en_az_aralik_dolmus(session, arama):
    is_yap(session, arama, bitis=SIMDI - timedelta(hours=4))
    assert sira.is_ekle(session, arama, "arabam", "hizli", "elle", SIMDI)


def test_giris_isi_cift_eklenmez(session):
    sira.is_ekle(session, None, "sahibinden", "giris", "elle", SIMDI)
    with pytest.raises(sira.EklenemezHatasi):
        sira.is_ekle(session, None, "sahibinden", "giris", "elle", SIMDI)


def test_siradakini_al_en_eskiyi_alir(session, arama):
    ikinci = is_yap(session, arama, site="sahibinden", durum="bekliyor", planlanan=SIMDI)
    birinci = is_yap(session, arama, durum="bekliyor", planlanan=SIMDI - timedelta(minutes=5))
    a = sira.siradakini_al(session, SIMDI)
    assert a.id == birinci.id and a.durum == "calisiyor" and a.baslangic == SIMDI
    assert sira.siradakini_al(session, SIMDI).id == ikinci.id
    assert sira.siradakini_al(session, SIMDI) is None


def test_yarim_kalan_isler_hataya_doner(session, arama):
    a = is_yap(session, arama, durum="calisiyor")
    b = is_yap(session, arama, site="sahibinden", durum="kullanici_bekleniyor")
    assert sira.yarim_kalanlari_kapat(session, SIMDI) == 2
    for i in (a, b):
        session.refresh(i)
        assert i.durum == "hata" and i.sebep == "İşçi yeniden başladı" and i.bitis == SIMDI


def test_bitir(session, arama):
    i = is_yap(session, arama, durum="calisiyor")
    sira.bitir(session, i, "atlandi", SIMDI, "neden")
    assert (i.durum, i.bitis, i.sebep) == ("atlandi", SIMDI, "neden")


def test_bugun_kullanilan_dunu_saymaz(session, arama):
    is_yap(session, arama, baslangic=SIMDI - timedelta(days=1), sayfa_sayisi=10, detay_acilan=10)
    is_yap(session, arama, baslangic=SIMDI - timedelta(hours=1), sayfa_sayisi=3, detay_acilan=5)
    is_yap(session, arama, site="sahibinden", baslangic=SIMDI, sayfa_sayisi=7)
    assert sira.bugun_kullanilan(session, "arabam", SIMDI, TZ) == (3, 5)


def test_kacanlari_ekle_bir_kez(session, arama):
    eklenen = sira.kacanlari_ekle(session, [arama], SIMDI)
    assert len(eklenen) == 1 and eklenen[0].tetikleyen == "kacan" and eklenen[0].site == "arabam"
    assert sira.kacanlari_ekle(session, [arama], SIMDI) == []


def test_kacanlari_ekle_zaten_calismis(session, arama):
    is_yap(session, arama, planlanan=datetime(2026, 12, 7, 9, 5, tzinfo=IST),
           bitis=datetime(2026, 12, 7, 9, 0, tzinfo=IST) - timedelta(hours=5))
    assert sira.kacanlari_ekle(session, [arama], SIMDI) == []


def test_kacanlari_ekle_detayli_oncelikli(session, arama):
    arama.program = [
        {"gunler": [0], "saat": "08:00", "mod": "hizli", "siteler": ["arabam"]},
        {"gunler": [0], "saat": "09:00", "mod": "detayli", "siteler": ["arabam"]},
    ]
    eklenen = sira.kacanlari_ekle(session, [arama], SIMDI)
    assert [i.mod for i in eklenen] == ["detayli"]


def test_kacanlari_ekle_otomatik_kapali(session, arama):
    arama.otomatik = False
    assert sira.kacanlari_ekle(session, [arama], SIMDI) == []
    assert session.scalars(select(TaramaIsi)).all() == []


def test_kacanlari_ekle_arada_calisan_sonrakini_kapatmaz(session, arama):
    arama.program = [
        {"gunler": [0], "saat": "08:00", "mod": "hizli", "siteler": ["arabam"]},
        {"gunler": [0], "saat": "09:30", "mod": "hizli", "siteler": ["arabam"]},
    ]
    # 08:30'da çalışmış iş 08:00'ı karşılar, 09:30 hâlâ kaçmış
    is_yap(session, arama, planlanan=datetime(2026, 12, 7, 8, 30, tzinfo=IST),
           bitis=SIMDI - timedelta(hours=5))
    assert len(sira.kacanlari_ekle(session, [arama], SIMDI)) == 1
