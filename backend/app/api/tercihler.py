from fastapi import APIRouter, Depends
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import tercih
from app.db import get_session
from app.models import Ilan

router = APIRouter(prefix="/api/tercihler", tags=["tercihler"])


@router.get("")
def getir(session: Session = Depends(get_session)) -> dict:
    nedenler = dict(session.execute(select(Ilan.ilgilenmeme_nedeni, func.count()).where(
        Ilan.ilgilenmiyorum.is_(True), Ilan.ilgilenmeme_nedeni.is_not(None)).group_by(Ilan.ilgilenmeme_nedeni)).all())
    return {
        "kurallar": tercih.ogren(session).sozluk(),
        "nedenler": {tercih.NEDEN_ADLARI[k]: v for k, v in nedenler.items()},
        "takip_sayisi": session.scalar(select(func.count()).where(Ilan.takip.is_(True))),
        "red_sayisi": session.scalar(select(func.count()).where(Ilan.ilgilenmiyorum.is_(True))),
        "puan_hazir": tercih.puan_modeli(session) is not None,
        "gereken": tercih.EN_AZ_ETIKET,
    }


@router.delete("")
def sifirla(session: Session = Depends(get_session)) -> dict:
    """Öğrenilen kuralları sıfırlar: nedenler silinir; ilgilenmiyorum ve satıldı işaretleri kalır."""
    session.execute(update(Ilan).where(Ilan.ilgilenmeme_nedeni.is_not(None), Ilan.ilgilenmeme_nedeni != "satilmis")
                    .values(ilgilenmeme_nedeni=None))
    session.commit()
    return {"tamam": True}
