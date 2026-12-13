"""Otomatik tarama: elle başlatma, iş listesi, iptal/devam, sahibinden girişi, genel ayarlar."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Arama, AramaIlan, Ilan, TaramaIsi
from app.piyasa import KALKTI
from app.semalar import EksikDetaySatiri, ElleTaramaGirdi, TaramaIsiCikti
from app.tarama import sira
from app.tarama.ayarlar import GenelTaramaAyarlari, etkin_ayarlar, genel_oku, genel_yaz, oturum_oku

router = APIRouter(prefix="/api/taramalar", tags=["taramalar"])


def _cikti(i: TaramaIsi, arama_adi: str | None) -> TaramaIsiCikti:
    return TaramaIsiCikti(arama_adi=arama_adi, **{k: getattr(i, k) for k in TaramaIsiCikti.model_fields
                                                   if k != "arama_adi"})


def _ad(session: Session, i: TaramaIsi) -> str | None:
    return session.get(Arama, i.arama_id).ad if i.arama_id else None


def _getir(session: Session, is_id: int) -> TaramaIsi:
    i = session.get(TaramaIsi, is_id)
    if i is None:
        raise HTTPException(404, "Tarama işi bulunamadı")
    return i


@router.post("", response_model=list[TaramaIsiCikti])
def baslat(girdi: ElleTaramaGirdi, session: Session = Depends(get_session)):
    arama = session.get(Arama, girdi.arama_id)
    if arama is None:
        raise HTTPException(404, "Arama bulunamadı")
    simdi = datetime.now(timezone.utc)
    isler = []
    acik = etkin_ayarlar(session, arama).siteler
    siteler = [s for s in dict.fromkeys(girdi.siteler) if acik.get(s, True)] or list(dict.fromkeys(girdi.siteler))
    try:
        for site in siteler:
            isler.append(sira.is_ekle(session, arama, site, girdi.mod, "elle", simdi, zorla=girdi.zorla))
    except sira.EklenemezHatasi as e:
        session.rollback()
        return JSONResponse(status_code=409, content={
            "detail": str(e), "zorla_gerekli": isinstance(e, sira.AralikHatasi)})
    session.commit()
    return [_cikti(i, arama.ad) for i in isler]


@router.get("", response_model=list[TaramaIsiCikti])
def listele(adet: int = 50, arama_id: int | None = None, session: Session = Depends(get_session)):
    sorgu = (select(TaramaIsi, Arama.ad).outerjoin(Arama, Arama.id == TaramaIsi.arama_id)
             .order_by(TaramaIsi.planlanan.desc(), TaramaIsi.id.desc()))
    if arama_id is not None:
        sorgu = sorgu.where(TaramaIsi.arama_id == arama_id)
    return [_cikti(i, ad) for i, ad in session.execute(sorgu.limit(min(adet, 500))).all()]


@router.get("/eksik", response_model=list[EksikDetaySatiri])
def eksik_detaylar(session: Session = Depends(get_session)):
    """Arama ve site başına yayındaki, detayı hiç taranmamış ilan sayısı (Eksik detayları tara için)."""
    simdi = datetime.now(timezone.utc)
    satirlar = session.execute(
        select(Arama.id, Arama.ad, Ilan.kaynak, func.count())
        .join(AramaIlan, AramaIlan.arama_id == Arama.id).join(Ilan, Ilan.id == AramaIlan.ilan_id)
        .where(Ilan.detay_zamani.is_(None), Ilan.son_gorulme >= simdi - KALKTI,
               Ilan.ilgilenmiyorum.is_not(True), Ilan.satildi.is_not(True))
        .group_by(Arama.id, Arama.ad, Ilan.kaynak).order_by(Arama.ad, Ilan.kaynak)).all()
    return [EksikDetaySatiri(arama_id=a, arama_adi=ad, site=site, adet=n) for a, ad, site, n in satirlar]


@router.post("/giris", response_model=TaramaIsiCikti)
def giris(session: Session = Depends(get_session)):
    try:
        i = sira.is_ekle(session, None, "sahibinden", "giris", "elle", datetime.now(timezone.utc))
    except sira.EklenemezHatasi as e:
        raise HTTPException(409, str(e))
    session.commit()
    return _cikti(i, None)


@router.get("/ayarlar", response_model=GenelTaramaAyarlari)
def ayarlar_getir(session: Session = Depends(get_session)):
    return genel_oku(session)


@router.put("/ayarlar", response_model=GenelTaramaAyarlari)
def ayarlar_yaz(girdi: GenelTaramaAyarlari, session: Session = Depends(get_session)):
    genel_yaz(session, girdi)
    session.commit()
    return girdi


@router.get("/oturum")
def oturum(session: Session = Depends(get_session)):
    o = oturum_oku(session, "sahibinden")
    alanlar = ("son_giris", "son_deneme", "basarisiz", "giris_istendi", "bilgiler_var")
    return {"sahibinden": {"bilgiler_var": False, "basarisiz": False,
                           **{k: v for k, v in o.items() if k in alanlar}}}


@router.post("/{is_id}/iptal", response_model=TaramaIsiCikti)
def iptal(is_id: int, session: Session = Depends(get_session)):
    i = _getir(session, is_id)
    if i.durum == "bekliyor":
        sira.bitir(session, i, "iptal", datetime.now(timezone.utc), "Kullanıcı iptal etti")
    elif i.durum in ("calisiyor", "kullanici_bekleniyor"):
        i.iptal_istendi = True
    session.commit()
    return _cikti(i, _ad(session, i))


@router.post("/{is_id}/devam", response_model=TaramaIsiCikti)
def devam(is_id: int, session: Session = Depends(get_session)):
    i = _getir(session, is_id)
    if i.durum != "kullanici_bekleniyor":
        raise HTTPException(409, "Bu iş kullanıcı beklemiyor")
    i.devam_istendi = True
    session.commit()
    return _cikti(i, _ad(session, i))
