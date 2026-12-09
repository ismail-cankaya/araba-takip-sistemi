from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import piyasa, satici
from app.db import get_session

router = APIRouter(prefix="/api/piyasa", tags=["piyasa"])
satici_router = APIRouter(tags=["satici"])


class Hafta(BaseModel):
    hafta: date
    medyan: int
    adet: int
    endeks: float | None = None  # yıl/km/vitese göre düzeltilmiş fiyat (100 = model tahmini)


class Nokta(BaseModel):
    ilan_id: int
    yil: int | None
    km: int | None
    fiyat: int
    sapma_yuzde: float | None


class Egilim(BaseModel):
    durum: str
    aylik_yuzde: float | None
    adet_degisim: int | None
    hafta_sayisi: int
    yorum: str


class PiyasaOzeti(BaseModel):
    aktif_adet: int
    medyan_fiyat: int | None
    haftalik: list[Hafta]
    egilim: Egilim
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


class SaticiGirdisi(BaseModel):
    marka_anahtar: str = Field(min_length=1, max_length=100)
    model_anahtar: str = Field(min_length=1, max_length=100)
    yil: int = Field(ge=1980, le=2100)
    km: int = Field(ge=0, le=2_000_000)
    vites: str | None = None
    fiyat: int | None = Field(None, gt=0)


@satici_router.post("/api/satici")
def satici_modu(g: SaticiGirdisi, session: Session = Depends(get_session)) -> dict:
    return satici.degerle(session, g.marka_anahtar, g.model_anahtar, g.yil, g.km, g.vites, g.fiyat,
                          datetime.now(timezone.utc))
