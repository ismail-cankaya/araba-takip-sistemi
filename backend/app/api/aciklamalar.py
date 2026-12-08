from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import aciklama
from app.db import get_session
from app.models import Ilan
from app.semalar import AciklamaCikti

router = APIRouter(prefix="/api/aciklamalar", tags=["aciklamalar"])


class AciklamaGirdi(BaseModel):
    kaynak: Literal["arabam", "sahibinden"]
    sayfa_url: str
    metin: str = Field(min_length=20, max_length=20000)


@router.post("", response_model=AciklamaCikti)
def analiz(girdi: AciklamaGirdi, session: Session = Depends(get_session)):
    no = aciklama.ilan_no(girdi.sayfa_url)
    ilan = session.scalar(select(Ilan).where(Ilan.kaynak == girdi.kaynak, Ilan.kaynak_ilan_no == no)) if no else None
    if ilan is None:
        raise HTTPException(404, "Bu ilan sistemde yok: önce ilanın çıktığı arama sayfasını kaydedin, "
                                 "sonra açıklamayı gönderin.")
    d = aciklama.analiz_et(session, ilan, girdi.metin)
    session.commit()
    return AciklamaCikti(ilan_id=ilan.id, durum=d.durum, kaynak=d.kaynak, alanlar=d.alanlar, hata=d.hata, zaman=d.zaman)
