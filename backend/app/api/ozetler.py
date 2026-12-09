from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ozet
from app.config import ayarlar
from app.db import get_session
from app.models import GunlukOzet

router = APIRouter(prefix="/api/ozetler", tags=["ozetler"])


class OzetCikti(BaseModel):
    tarih: date
    metin: str
    yorum: str | None
    yorum_kaynagi: str | None
    gonderildi: bool
    zaman: datetime
    veri: dict


class OzetGirdi(BaseModel):
    gonder: bool = False


@router.get("", response_model=list[OzetCikti])
def listele(session: Session = Depends(get_session)):
    return session.scalars(select(GunlukOzet).order_by(GunlukOzet.tarih.desc()).limit(30)).all()


@router.post("", response_model=OzetCikti)
def olustur(girdi: OzetGirdi, session: Session = Depends(get_session)):
    """Bugünün özetini yeniden oluşturur; `gonder` true ise bildirim de gönderir."""
    simdi = datetime.now(timezone.utc)
    o = ozet.olustur(session, simdi.astimezone(ZoneInfo(ayarlar.saat_dilimi)).date(), simdi, girdi.gonder)
    session.commit()
    return OzetCikti.model_validate(o, from_attributes=True)
