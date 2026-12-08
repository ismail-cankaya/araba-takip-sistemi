from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import piyasa
from app.db import get_session

router = APIRouter(prefix="/api/piyasa", tags=["piyasa"])


class Hafta(BaseModel):
    hafta: date
    medyan: int
    adet: int


class Nokta(BaseModel):
    ilan_id: int
    yil: int | None
    km: int | None
    fiyat: int
    sapma_yuzde: float | None


class PiyasaOzeti(BaseModel):
    aktif_adet: int
    medyan_fiyat: int | None
    haftalik: list[Hafta]
    kalkan_adet: int
    ortalama_yayin_gun: int | None
    dagilim: list[Nokta]


class ModelSatiri(BaseModel):
    marka: str | None
    model: str | None
    marka_anahtar: str
    model_anahtar: str
    adet: int


@router.get("/modeller", response_model=list[ModelSatiri])
def model_listesi(session: Session = Depends(get_session)):
    return piyasa.modeller(session)


@router.get("", response_model=PiyasaOzeti)
def ozet(marka_anahtar: str, model_anahtar: str, session: Session = Depends(get_session)):
    return piyasa.ozet(session, marka_anahtar, model_anahtar)
