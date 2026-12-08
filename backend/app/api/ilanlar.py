from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_session
from app import degerleme as dg
from app.config import ayarlar
from app.models import Arama, AramaIlan, Degerleme, FiyatGoruntusu, Ilan, IlanDetayi
from app.semalar import (
    AciklamaBilgi, AramaKisa, DegerlemeBilgi, DegerlemeYetersiz, FiyatNoktasi, IlanDetay, IlanGuncelle, IlanListesi, IlanOzet,
)

router = APIRouter(prefix="/api/ilanlar", tags=["ilanlar"])

YENI_SURESI = timedelta(hours=48)
Siralama = Literal["yeni", "fiyat_artan", "fiyat_azalan", "km", "yil", "dusus", "firsat"]


def _ilk_fiyatlar():
    """İlan başına ilk görülen fiyat."""
    sirali = select(
        FiyatGoruntusu.ilan_id,
        FiyatGoruntusu.fiyat,
        func.row_number().over(
            partition_by=FiyatGoruntusu.ilan_id, order_by=(FiyatGoruntusu.zaman, FiyatGoruntusu.id)
        ).label("sira"),
    ).subquery()
    return select(sirali.c.ilan_id, sirali.c.fiyat.label("ilk_fiyat")).where(sirali.c.sira == 1).subquery()


def _ozet_alanlari(ilan: Ilan, simdi: datetime, d: Degerleme | None) -> dict:
    fiyatlar = [f.fiyat for f in ilan.fiyatlar]
    ilk = fiyatlar[0] if fiyatlar else ilan.son_fiyat
    onceki = fiyatlar[-2] if len(fiyatlar) > 1 else None
    return dict(
        id=ilan.id, kaynak=ilan.kaynak, kaynak_ilan_no=ilan.kaynak_ilan_no, url=ilan.url,
        model_adi=ilan.model_adi, marka=ilan.marka, model=ilan.model, seri=ilan.seri, yil=ilan.yil,
        km=ilan.km, yakit=ilan.yakit, vites=ilan.vites, renk=ilan.renk, son_fiyat=ilan.son_fiyat,
        ilk_fiyat=ilk, onceki_fiyat=onceki,
        dusus_yuzde=round((ilk - ilan.son_fiyat) / ilk * 100, 1) if ilk and ilk != ilan.son_fiyat else None,
        il=ilan.il, ilce=ilan.ilce, satici_tipi=ilan.satici_tipi, resim_url=ilan.resim_url,
        ilan_tarihi=ilan.ilan_tarihi, ilk_gorulme=ilan.ilk_gorulme, son_gorulme=ilan.son_gorulme,
        gun=(simdi - ilan.ilk_gorulme).days, yeni=simdi - ilan.ilk_gorulme < YENI_SURESI,
        takip=ilan.takip, ilgilenmiyorum=ilan.ilgilenmiyorum,
        adil_deger=d.adil_deger if d else None, sapma_yuzde=d.sapma_yuzde if d else None,
    )


@router.get("", response_model=IlanListesi)
def listele(
    arama_id: int | None = None,
    siralama: Siralama = "yeni",
    kaynak: str | None = None,
    sadece_takip: bool = False,
    ilgilenmiyorum_gizle: bool = True,
    sayfa: int = 1,
    adet: int = 50,
    session: Session = Depends(get_session),
):
    ilk = _ilk_fiyatlar()
    sorgu = (select(Ilan, Degerleme).join(ilk, ilk.c.ilan_id == Ilan.id)
             .outerjoin(Degerleme, Degerleme.ilan_id == Ilan.id))
    if arama_id is not None:
        sorgu = sorgu.join(AramaIlan, AramaIlan.ilan_id == Ilan.id).where(
            AramaIlan.arama_id == arama_id, AramaIlan.filtre_ici.is_(True))
    if kaynak:
        sorgu = sorgu.where(Ilan.kaynak == kaynak)
    if sadece_takip:
        sorgu = sorgu.where(Ilan.takip.is_(True))
    if ilgilenmiyorum_gizle:
        sorgu = sorgu.where(Ilan.ilgilenmiyorum.is_(False))

    toplam = session.scalar(select(func.count()).select_from(sorgu.subquery()))
    dusus = (ilk.c.ilk_fiyat - Ilan.son_fiyat) * 1.0 / ilk.c.ilk_fiyat
    sira = {
        "yeni": [Ilan.ilk_gorulme.desc(), Ilan.id.desc()],
        "fiyat_artan": [Ilan.son_fiyat.asc(), Ilan.id],
        "fiyat_azalan": [Ilan.son_fiyat.desc(), Ilan.id],
        "km": [Ilan.km.asc().nulls_last(), Ilan.id],
        "yil": [Ilan.yil.desc().nulls_last(), Ilan.id],
        "dusus": [dusus.desc(), Ilan.id],
        "firsat": [Degerleme.sapma_yuzde.asc().nulls_last(), Ilan.id],
    }[siralama]
    adet = max(1, min(adet, 200))
    satirlar = session.execute(
        sorgu.options(selectinload(Ilan.fiyatlar)).order_by(*sira).offset((max(sayfa, 1) - 1) * adet).limit(adet)
    ).all()
    simdi = datetime.now(timezone.utc)
    return IlanListesi(toplam=toplam or 0, ogeler=[IlanOzet(**_ozet_alanlari(i, simdi, d)) for i, d in satirlar])


def _detay(session: Session, ilan: Ilan) -> IlanDetay:
    aramalar = session.execute(
        select(Arama.id, Arama.ad).join(AramaIlan, AramaIlan.arama_id == Arama.id)
        .where(AramaIlan.ilan_id == ilan.id).order_by(Arama.id)
    ).all()
    d = session.get(Degerleme, ilan.id)
    yetersiz = None
    if d is None:
        yetersiz = DegerlemeYetersiz(
            orneklem=dg.grup_ornek_sayisi(session, ilan.marka_anahtar, ilan.model_anahtar),
            gereken=ayarlar.degerleme_min_ornek)
    return IlanDetay(
        **_ozet_alanlari(ilan, datetime.now(timezone.utc), d),
        degerleme=DegerlemeBilgi(adil_deger=d.adil_deger, alt=d.alt, ust=d.ust, sapma_yuzde=d.sapma_yuzde,
                                 orneklem=d.orneklem, uyari=dg.uyari(d)) if d else None,
        degerleme_yetersiz=yetersiz,
        aciklama=AciklamaBilgi.model_validate(a, from_attributes=True) if (a := session.get(IlanDetayi, ilan.id)) else None,
        notu=ilan.notu,
        fiyat_gecmisi=[FiyatNoktasi(zaman=f.zaman, fiyat=f.fiyat) for f in ilan.fiyatlar],
        aramalar=[AramaKisa(id=i, ad=ad) for i, ad in aramalar],
    )


def _getir(session: Session, ilan_id: int) -> Ilan:
    ilan = session.get(Ilan, ilan_id)
    if ilan is None:
        raise HTTPException(404, "İlan bulunamadı")
    return ilan


@router.get("/{ilan_id}", response_model=IlanDetay)
def getir(ilan_id: int, session: Session = Depends(get_session)):
    return _detay(session, _getir(session, ilan_id))


@router.patch("/{ilan_id}", response_model=IlanDetay)
def guncelle(ilan_id: int, girdi: IlanGuncelle, session: Session = Depends(get_session)):
    ilan = _getir(session, ilan_id)
    for ad, deger in girdi.model_dump(exclude_unset=True).items():
        setattr(ilan, ad, deger)
    session.commit()
    return _detay(session, ilan)
