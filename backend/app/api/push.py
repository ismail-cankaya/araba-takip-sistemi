from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import push
from app.db import get_session

router = APIRouter(prefix="/api/push", tags=["push"])


class Anahtarlar(BaseModel):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=100)


class Abonelik(BaseModel):
    endpoint: str = Field(pattern=r"^https://", max_length=2000)
    keys: Anahtarlar


class Cikis(BaseModel):
    endpoint: str = Field(max_length=2000)


@router.get("/anahtar")
def anahtar(session: Session = Depends(get_session)) -> dict:
    a = push.acik_anahtar(session)
    session.commit()
    return {"acik_anahtar": a}


@router.post("/abonelik", status_code=204)
def abone_ol(g: Abonelik, session: Session = Depends(get_session)) -> Response:
    push.abone_ol(session, g.endpoint, g.keys.p256dh, g.keys.auth)
    session.commit()
    return Response(status_code=204)


@router.delete("/abonelik", status_code=204)
def cik(g: Cikis, session: Session = Depends(get_session)) -> Response:
    push.abonelikten_cik(session, g.endpoint)
    session.commit()
    return Response(status_code=204)


@router.post("/deneme")
def deneme(session: Session = Depends(get_session)) -> dict:
    n = push.gonder(session, "Araba Fiyat Takip", "Deneme bildirimi: bildirimler bu cihaza ulaşıyor.")
    session.commit()
    return {"gonderilen": n}
