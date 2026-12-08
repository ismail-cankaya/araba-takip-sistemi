"""Piyasa panosu: model bazında haftalık medyan ilan fiyatı ve yayında kalma süresi.

Yarı elle toplamada her sayfa her gün okunmadığından "kalktı" bir tahmindir:
14 gündür görülmeyen ilan muhtemelen kalkmış sayılır.
"""
from datetime import date, datetime, time, timedelta, timezone
from statistics import median

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Degerleme, Ilan

KALKTI = timedelta(days=14)
HAFTA_SAYISI = 26


def _pazartesi(g: date) -> date:
    return g - timedelta(days=g.weekday())


def _fiyat(ilan: Ilan, an: datetime) -> int:
    once = [f.fiyat for f in ilan.fiyatlar if f.zaman <= an]
    return once[-1] if once else (ilan.fiyatlar[0].fiyat if ilan.fiyatlar else ilan.son_fiyat)


def ozet(session: Session, marka_anahtar: str, model_anahtar: str, simdi: datetime | None = None) -> dict:
    simdi = simdi or datetime.now(timezone.utc)
    satirlar = session.execute(
        select(Ilan, Degerleme).outerjoin(Degerleme, Degerleme.ilan_id == Ilan.id)
        .where(Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar)
        .options(selectinload(Ilan.fiyatlar))
    ).all()
    ilanlar = [i for i, _ in satirlar]
    aktif = [(i, d) for i, d in satirlar if i.son_gorulme >= simdi - KALKTI]
    kalkan = [i for i in ilanlar if i.son_gorulme < simdi - KALKTI]

    haftalik = []
    bu_hafta = _pazartesi(simdi.date())
    for n in range(HAFTA_SAYISI - 1, -1, -1):
        bas_g = bu_hafta - timedelta(weeks=n)
        bas = datetime.combine(bas_g, time.min, tzinfo=timezone.utc)
        son = bas + timedelta(days=7) - timedelta(microseconds=1)
        fiyatlar = [_fiyat(i, son) for i in ilanlar if i.ilk_gorulme <= son and i.son_gorulme >= bas]
        if fiyatlar:
            haftalik.append({"hafta": bas_g, "medyan": int(median(fiyatlar)), "adet": len(fiyatlar)})

    sureler = [(i.son_gorulme.date() - min(i.ilan_tarihi or i.ilk_gorulme.date(), i.ilk_gorulme.date())).days
               for i in kalkan]
    return {
        "aktif_adet": len(aktif),
        "medyan_fiyat": int(median(i.son_fiyat for i, _ in aktif)) if aktif else None,
        "haftalik": haftalik,
        "kalkan_adet": len(kalkan),
        "ortalama_yayin_gun": round(sum(sureler) / len(sureler)) if sureler else None,
        "dagilim": [{"ilan_id": i.id, "yil": i.yil, "km": i.km, "fiyat": i.son_fiyat,
                     "sapma_yuzde": d.sapma_yuzde if d else None} for i, d in aktif],
    }


def modeller(session: Session) -> list[dict]:
    satirlar = session.execute(
        select(Ilan.marka_anahtar, Ilan.model_anahtar, func.min(Ilan.marka), func.min(Ilan.model), func.count())
        .where(Ilan.marka_anahtar.is_not(None), Ilan.model_anahtar.is_not(None))
        .group_by(Ilan.marka_anahtar, Ilan.model_anahtar)
        .order_by(func.count().desc(), Ilan.marka_anahtar, Ilan.model_anahtar)
    ).all()
    return [{"marka": m, "model": mo, "marka_anahtar": ma, "model_anahtar": moa, "adet": n}
            for ma, moa, m, mo, n in satirlar]
