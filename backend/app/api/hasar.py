from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import hasar
from app.db import get_session

router = APIRouter(prefix="/api/hasar-tercihi", tags=["hasar"])

Parca = Literal["on_tampon", "kaput", "tavan", "bagaj", "arka_tampon", "sol_on_camurluk", "sol_on_kapi",
                "sol_arka_kapi", "sol_arka_camurluk", "sag_on_camurluk", "sag_on_kapi", "sag_arka_kapi",
                "sag_arka_camurluk"]


class HasarTercihiGirdi(BaseModel):
    parcalar: dict[Parca, Literal["farketmez", "degisen", "boya"]] = {}
    en_cok_degisen: int | None = Field(None, ge=0, le=13)
    en_cok_boyali: int | None = Field(None, ge=0, le=13)
    tramer_ust: int | None = Field(None, ge=0)
    agir_hasar: bool = False
    eylem: Literal["isaretle", "gizle"] = "isaretle"


@router.get("")
def getir(session: Session = Depends(get_session)) -> dict:
    return hasar.tercih_getir(session)


@router.put("")
def kaydet(girdi: HasarTercihiGirdi, session: Session = Depends(get_session)) -> dict:
    t = girdi.model_dump()
    t["parcalar"] = {p: k for p, k in t["parcalar"].items() if k != "farketmez"}
    sonuc = hasar.tercih_kaydet(session, t)
    session.commit()
    return sonuc
