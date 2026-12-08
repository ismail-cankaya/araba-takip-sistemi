from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import sabitler
from app.db import get_session
from app.models import Ilan, MarkaModelAgaci

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/saglik")
def saglik():
    return {"durum": "ok"}


@router.get("/meta")
def meta(session: Session = Depends(get_session)):
    markalar: dict[str, str] = {}
    agac = session.get(MarkaModelAgaci, "arabam")
    for m in agac.agac["markalar"] if agac else []:
        markalar[m["anahtar"]] = m["ad"]
    modeller: dict[str, dict[str, str]] = {}
    satirlar = session.execute(
        select(Ilan.marka_anahtar, Ilan.marka, Ilan.model_anahtar, Ilan.model)
        .where(Ilan.marka_anahtar.is_not(None)).distinct()
    ).all()
    for marka_a, marka, model_a, model in satirlar:
        markalar.setdefault(marka_a, marka)
        if model_a:
            modeller.setdefault(marka_a, {})[model_a] = model
    return {
        "yakitlar": sabitler.YAKITLAR,
        "vitesler": sabitler.VITESLER,
        "satici_tipleri": sabitler.SATICI_TIPLERI,
        "kasalar": sabitler.KASALAR,
        "renkler": sabitler.RENKLER,
        "iller": sabitler.ILLER,
        "markalar": [{"ad": ad, "anahtar": a} for a, ad in sorted(markalar.items(), key=lambda x: x[1])],
        "modeller": {
            m: [{"ad": ad, "anahtar": a} for a, ad in sorted(d.items(), key=lambda x: x[1])]
            for m, d in modeller.items()
        },
    }
