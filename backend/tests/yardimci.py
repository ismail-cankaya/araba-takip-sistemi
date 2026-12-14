import random
from datetime import datetime, timedelta, timezone

from app.models import FiyatGoruntusu, Ilan

SIMDI = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)


def ilan_ekle(session, no, *, fiyat, yil=2014, km=150000, marka="Renault", model="Clio",
              vites="duz", yakit="benzin_lpg", gorulme=None, ilk=None, kaynak="arabam", fiyatlar=None, il="Ankara",
              **diger):
    gorulme = gorulme or SIMDI
    ilk = ilk or gorulme
    diger.setdefault("detay_zamani", gorulme)  # varsayılan: detayı taranmış ilan
    i = Ilan(kaynak=kaynak, kaynak_ilan_no=str(no), url=f"https://www.arabam.com/ilan/x-{no}",
             model_adi=f"{marka} {model}", marka=marka, marka_anahtar=marka.lower(), model=model,
             model_anahtar=model.lower(), yil=yil, km=km, yakit=yakit, vites=vites, il=il,
             ilk_gorulme=ilk, son_gorulme=gorulme, son_fiyat=fiyat, **diger)
    session.add(i)
    session.flush()
    for zaman, f in (fiyatlar or [(ilk, fiyat)]):
        session.add(FiyatGoruntusu(ilan_id=i.id, zaman=zaman, fiyat=f))
    session.flush()
    return i


def sentetik_fiyat(yil, km, gurultu=0.0):
    return int(600000 * 1.10 ** (yil - 2014) * (km / 150000) ** -0.20 * (1 + gurultu))


def pazar_ekle(session, adet=40, baslangic_no=1000, tohum=1, **diger):
    r = random.Random(tohum)
    ilanlar = []
    for n in range(adet):
        yil = r.randint(2009, 2019)
        km = r.randint(60, 250) * 1000
        ilanlar.append(ilan_ekle(session, baslangic_no + n, yil=yil, km=km,
                                 fiyat=sentetik_fiyat(yil, km, r.uniform(-0.04, 0.04)), **diger))
    return ilanlar
