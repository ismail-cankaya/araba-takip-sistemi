"""Detaylı taramada açıklaması okunacak ilanların seçimi."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.kayit import YakalamaSonucu
from app.models import Degerleme, FiyatGoruntusu, Ilan, IlanDetayi


def detay_adaylari(session: Session, sonuc: YakalamaSonucu, gorulen_idler: list[int], kurallar: list[str],
                   azami: int) -> list[Ilan]:
    if azami <= 0 or not gorulen_idler:
        return []
    secilen: set[int] = set()
    if "hepsi" in kurallar:
        secilen.update(gorulen_idler)
    if "yeni" in kurallar:
        secilen.update(i.id for i in sonuc.yeni_ilanlar)
    if "fiyat_degisen" in kurallar:
        secilen.update(d[0].id for d in sonuc.dusenler)
        bu_tarama = select(FiyatGoruntusu.ilan_id).where(
            FiyatGoruntusu.ilan_id.in_(gorulen_idler), FiyatGoruntusu.zaman == sonuc.yakalama.zaman)
        birden_cok = (select(FiyatGoruntusu.ilan_id).where(FiyatGoruntusu.ilan_id.in_(gorulen_idler))
                      .group_by(FiyatGoruntusu.ilan_id).having(func.count() > 1))
        secilen.update(session.scalars(bu_tarama.intersect(birden_cok)))
    if "analizsiz" in kurallar:
        analizli = set(session.scalars(select(IlanDetayi.ilan_id).where(
            IlanDetayi.ilan_id.in_(gorulen_idler), IlanDetayi.durum == "tamam")))
        secilen.update(i for i in gorulen_idler if i not in analizli)
    if not secilen:
        return []
    satirlar = session.execute(
        select(Ilan, Degerleme.sapma_yuzde).outerjoin(Degerleme, Degerleme.ilan_id == Ilan.id)
        .where(Ilan.id.in_(secilen), Ilan.ilgilenmiyorum.is_not(True), Ilan.satildi.is_not(True))
        .order_by(Degerleme.sapma_yuzde.asc().nulls_last(), Ilan.ilk_gorulme.desc(), Ilan.id)
        .limit(azami)).all()
    return [i for i, _ in satirlar]
