from urllib.parse import parse_qsl, urlsplit

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import zamanlayici
from app.db import get_session
from app.filtreler import AramaFiltreleri
from app.kaynaklar import arabam
from app.models import Arama, AramaIlan, MarkaModelAgaci, Yakalama
from app.semalar import AramaCikti, AramaGirdi

router = APIRouter(prefix="/api/aramalar", tags=["aramalar"])

SAYFA_PARAMETRELERI = {"page", "pagingoffset", "pagingsize"}


def arabam_linkleri(session: Session, arama: Arama) -> list[str]:
    ozel = (arama.linkler or {}).get("arabam_ozel") or []
    if ozel:
        return list(ozel)
    agac = session.get(MarkaModelAgaci, "arabam")
    yollar = {m["anahtar"]: m["yol"] for m in (agac.agac["markalar"] if agac else []) if m.get("yol")}
    return arabam.link_uret(AramaFiltreleri.model_validate(arama.filtreler or {}), yollar)


def _cikti(session: Session, arama: Arama) -> AramaCikti:
    son = session.scalar(select(func.max(Yakalama.zaman)).where(
        Yakalama.arama_id == arama.id, Yakalama.durum == "tamam"))
    sayi = session.scalar(select(func.count()).select_from(AramaIlan).where(
        AramaIlan.arama_id == arama.id, AramaIlan.filtre_ici.is_(True)))
    return AramaCikti(
        id=arama.id, ad=arama.ad, filtreler=arama.filtreler or {}, linkler=arama.linkler or {},
        saatler=arama.saatler or [], bildirim=arama.bildirim, aktif=arama.aktif,
        otomatik=arama.otomatik, program=arama.program or [], tarama_ayarlari=arama.tarama_ayarlari or {},
        arabam_linkleri=arabam_linkleri(session, arama),
        yerel_filtreler=arabam.yerel_filtreler(AramaFiltreleri.model_validate(arama.filtreler or {})),
        son_kayit=son, ilan_sayisi=sayi or 0,
    )


def _getir(session: Session, arama_id: int) -> Arama:
    arama = session.get(Arama, arama_id)
    if arama is None:
        raise HTTPException(404, "Arama bulunamadı")
    return arama


def _yaz(arama: Arama, girdi: AramaGirdi) -> None:
    arama.ad = girdi.ad
    arama.filtreler = girdi.filtreler.model_dump()
    arama.linkler = girdi.linkler.model_dump()
    arama.saatler = girdi.saatler
    arama.bildirim = girdi.bildirim
    arama.aktif = girdi.aktif
    arama.otomatik = girdi.otomatik
    arama.program = [s.model_dump() for s in girdi.program]
    arama.tarama_ayarlari = girdi.tarama_ayarlari.model_dump()


@router.get("", response_model=list[AramaCikti])
def listele(session: Session = Depends(get_session)):
    return [_cikti(session, a) for a in session.scalars(select(Arama).order_by(Arama.id))]


def _url_anahtari(url: str) -> tuple[str, frozenset]:
    p = urlsplit(url.strip())
    yol = (p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")).lower()
    parametreler = frozenset((k, v) for k, v in parse_qsl(p.query) if k.lower() not in SAYFA_PARAMETRELERI)
    return yol, parametreler


@router.get("/eslesen")
def eslesen(url: str, session: Session = Depends(get_session)):
    hedef = _url_anahtari(url)
    for arama in session.scalars(select(Arama).where(Arama.aktif.is_(True)).order_by(Arama.id)):
        linkler = arabam_linkleri(session, arama) + list((arama.linkler or {}).get("sahibinden", []))
        if any(_url_anahtari(l) == hedef for l in linkler):
            return {"arama_id": arama.id}
    return {"arama_id": None}


class OnizlemeGirdi(BaseModel):
    filtreler: AramaFiltreleri = AramaFiltreleri()


@router.post("/onizleme")
def onizleme(girdi: OnizlemeGirdi, session: Session = Depends(get_session)):
    """Kaydetmeden önce: bu filtrelerden üretilecek arabam.com linkleri ve yerelde kalacak filtreler."""
    gecici = Arama(filtreler=girdi.filtreler.model_dump(), linkler={})
    return {"arabam_linkleri": arabam_linkleri(session, gecici),
            "yerel_filtreler": arabam.yerel_filtreler(girdi.filtreler)}


@router.post("", response_model=AramaCikti, status_code=201)
def olustur(girdi: AramaGirdi, session: Session = Depends(get_session)):
    arama = Arama()
    _yaz(arama, girdi)
    session.add(arama)
    session.commit()
    zamanlayici.yenile_hepsi()
    return _cikti(session, arama)


@router.get("/{arama_id}", response_model=AramaCikti)
def getir(arama_id: int, session: Session = Depends(get_session)):
    return _cikti(session, _getir(session, arama_id))


@router.put("/{arama_id}", response_model=AramaCikti)
def guncelle(arama_id: int, girdi: AramaGirdi, session: Session = Depends(get_session)):
    arama = _getir(session, arama_id)
    _yaz(arama, girdi)
    session.commit()
    zamanlayici.yenile_hepsi()
    return _cikti(session, arama)


@router.delete("/{arama_id}", status_code=204)
def sil(arama_id: int, session: Session = Depends(get_session)):
    session.delete(_getir(session, arama_id))
    session.commit()
    zamanlayici.yenile_hepsi()
    return Response(status_code=204)


class SerbestGirdi(BaseModel):
    metin: str = Field(min_length=3, max_length=500)


@router.post("/serbest")
def serbest_cevir(girdi: SerbestGirdi, session: Session = Depends(get_session)) -> dict:
    """Serbest metni filtrelere çevirir; kaydetmez, forma doldurulmak üzere döndürür."""
    from app import serbest
    from app.api.meta import meta

    m = meta(session)
    markalar = {x["anahtar"]: x["ad"] for x in m["markalar"]}
    modeller = {marka: {x["anahtar"]: x["ad"] for x in liste} for marka, liste in m["modeller"].items()}
    return serbest.cevir(girdi.metin, markalar, modeller)
