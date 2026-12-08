from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import maliyet
from app.db import get_session
from app.models import Ilan

router = APIRouter(tags=["maliyet"])


class YakitFiyatlari(BaseModel):
    benzin: float | None = Field(None, gt=0)
    dizel: float | None = Field(None, gt=0)
    lpg: float | None = Field(None, gt=0)


class Tuketim(YakitFiyatlari):
    hibrit: float | None = Field(None, gt=0)


class AyarGuncelleme(BaseModel):
    yillik_km: int | None = Field(None, ge=1000, le=200000)
    yakit_fiyatlari: YakitFiyatlari | None = None
    tuketim: Tuketim | None = None
    lpg_benzin_orani: float | None = Field(None, ge=0, le=1)
    trafik_sigortasi: int | None = Field(None, ge=0)
    kasko_orani: float | None = Field(None, ge=0, le=0.2)
    bakim: int | None = Field(None, ge=0)
    yuksek_km_esigi: int | None = Field(None, ge=0)
    yuksek_km_ek_bakim: int | None = Field(None, ge=0)
    lpg_bakim: int | None = Field(None, ge=0)
    muayene: int | None = Field(None, ge=0)
    deger_kaybi_orani: float | None = Field(None, ge=-0.5, le=0.5)


@router.get("/api/maliyet/ayarlar")
def ayarlar(session: Session = Depends(get_session)) -> dict:
    return maliyet.ayarlari_getir(session)


@router.put("/api/maliyet/ayarlar")
def ayarlari_degistir(govde: AyarGuncelleme, session: Session = Depends(get_session)) -> dict:
    sonuc = maliyet.ayarlari_guncelle(session, govde.model_dump(exclude_none=True))
    session.commit()
    return sonuc


@router.get("/api/ilanlar/{ilan_id}/maliyet")
def ilan_maliyeti(ilan_id: int, yillik_km: int | None = Query(None, ge=1000, le=200000),
                  session: Session = Depends(get_session)) -> dict:
    ilan = session.get(Ilan, ilan_id)
    if ilan is None:
        raise HTTPException(404, "İlan bulunamadı")
    return maliyet.hesapla(ilan, maliyet.ayarlari_getir(session), datetime.now(UTC), yillik_km)
