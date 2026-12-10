from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timezone

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import aciklama, hasar
from app.db import get_session
from app.models import Ilan
from app.semalar import AciklamaCikti

router = APIRouter(prefix="/api/aciklamalar", tags=["aciklamalar"])


class AciklamaGirdi(BaseModel):
    kaynak: Literal["arabam", "sahibinden"]
    sayfa_url: str
    metin: str | None = Field(None, min_length=20, max_length=20000)
    hasar_html: str | None = Field(None, max_length=200000)  # yalnızca boya/değişen bölümü

    @model_validator(mode="after")
    def en_az_biri(self):
        if not self.metin and not self.hasar_html:
            raise ValueError("Açıklama metni ya da hasar bölümü gerekli")
        return self


@router.post("", response_model=AciklamaCikti)
def analiz(girdi: AciklamaGirdi, session: Session = Depends(get_session)):
    no = aciklama.ilan_no(girdi.sayfa_url)
    ilan = session.scalar(select(Ilan).where(Ilan.kaynak == girdi.kaynak, Ilan.kaynak_ilan_no == no)) if no else None
    if ilan is None:
        raise HTTPException(404, "Bu ilan sistemde yok: önce ilanın çıktığı arama sayfasını kaydedin, "
                                 "sonra açıklamayı gönderin.")
    simdi = datetime.now(timezone.utc)
    site = hasar.hasar_bul(girdi.kaynak, girdi.hasar_html) if girdi.hasar_html else None
    if site is not None:
        hasar.site_kaydet(session, ilan, site, simdi)
    if not girdi.metin:
        session.commit()
        if site is None:
            raise HTTPException(422, "Hasar bölümü okunamadı")
        return AciklamaCikti(ilan_id=ilan.id, durum="hasar", kaynak="site", alanlar={}, hata=None, zaman=simdi)
    d = aciklama.analiz_et(session, ilan, girdi.metin)
    session.commit()
    return AciklamaCikti(ilan_id=ilan.id, durum=d.durum, kaynak=d.kaynak, alanlar=d.alanlar, hata=d.hata, zaman=d.zaman)
