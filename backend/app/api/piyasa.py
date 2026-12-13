from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import hasar, piyasa, rehber, satici
from app.db import get_session
from app.semalar import IlanOzet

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


class YilBandi(BaseModel):
    yil: int
    adet: int
    en_dusuk: int
    dusuk_ust: int | None
    ortanca: int
    yuksek_alt: int | None
    en_yuksek: int
    az_veri: bool


class PiyasaOzeti(BaseModel):
    aktif_adet: int
    medyan_fiyat: int | None
    haftalik: list[Hafta]
    egilim: Egilim
    kalkan_adet: int
    ortalama_yayin_gun: int | None
    yillar: list[YilBandi]
    dagilim: list[Nokta]


class ModelSatiri(BaseModel):
    marka: str | None
    model: str | None
    marka_anahtar: str
    model_anahtar: str
    adet: int


class MarkaSatiri(BaseModel):
    marka: str | None
    marka_anahtar: str
    model_sayisi: int
    adet: int


@router.get("/markalar", response_model=list[MarkaSatiri])
def marka_listesi(session: Session = Depends(get_session)):
    return piyasa.markalar(session)


@router.get("/modeller", response_model=list[ModelSatiri])
def model_listesi(marka_anahtar: str | None = None, session: Session = Depends(get_session)):
    return piyasa.modeller(session, marka_anahtar)


class MarkaOzeti(BaseModel):
    adet: int  # İlanlar listesindeki sayı (yayından kalkanlar dahil)
    aktif_adet: int  # yayındaki (son 14 günde görülen) tekil araç
    model_sayisi: int
    medyan_fiyat: int | None  # yayındaki ilanların medyan fiyatı
    degisim_7: float | None  # model bazında medyan fiyat değişimi, %
    degisim_30: float | None
    firsat: int
    yeni: int


class MarkaOzetSatiri(MarkaOzeti):
    marka: str | None
    marka_anahtar: str


class MarkaOzetleri(BaseModel):
    toplam: MarkaOzeti
    markalar: list[MarkaOzetSatiri]


@router.get("/marka-ozetleri", response_model=MarkaOzetleri)
def marka_ozetleri(session: Session = Depends(get_session)):
    """İlanlar sekmeleri ve ana sayfa için; hasar tercihiyle gizlenen ilanlar listede olduğu gibi dışarıda."""
    return piyasa.marka_ozetleri(session, haric=hasar.gizli_idler(session, hasar.tercih_getir(session)))


@router.get("", response_model=PiyasaOzeti)
def ozet(marka_anahtar: str, model_anahtar: str, session: Session = Depends(get_session)):
    return piyasa.ozet(session, marka_anahtar, model_anahtar)


class FirsatIlani(IlanOzet):
    hasar_sinifi: str
    sinif_sapma_yuzde: float
    fiyat_kategorisi: str
    sinif_orneklem: int
    az_veri: bool
    az_veri_nedeni: str | None


class FirsatListesi(BaseModel):
    ilanlar: list[FirsatIlani]
    toplam: int
    detay_eksik: int = 0  # detayı taranmadığı için sıralamaya alınmayan yayındaki ilan
    not_: str | None = Field(None, alias="not", serialization_alias="not")


@router.get("/firsatlar", response_model=FirsatListesi, response_model_by_alias=True)
def firsat_listesi(marka_anahtar: str, model_anahtar: str, sayfa: int = Query(1, ge=1),
                   adet: int = Query(rehber.FIRSAT_SAYFA, ge=1, le=50), session: Session = Depends(get_session)):
    return rehber.firsatlar(session, marka_anahtar, model_anahtar, sayfa, adet)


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
