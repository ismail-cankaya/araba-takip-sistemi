"""Otomatik analiz kuyruğunun durumu ve elle çalıştırma."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app import analiz_kuyrugu, fotograf
from app.config import ayarlar
from app.db import get_session

router = APIRouter(prefix="/api/analiz", tags=["analiz"])


@router.get("/kuyruk")
def kuyruk(session: Session = Depends(get_session)):
    return {**analiz_kuyrugu.durum(session), "otomatik": ayarlar.otomatik_analiz}


@router.post("/kuyruk/calistir", status_code=202)
def calistir(arka: BackgroundTasks, session: Session = Depends(get_session)):
    if analiz_kuyrugu.durum(session)["calisiyor"] or fotograf.calisiyor_mu():
        raise HTTPException(409, "Bir analiz zaten sürüyor.")
    if analiz_kuyrugu.tarama_suruyor(session):
        raise HTTPException(409, "Tarama sürüyor; analiz tarama bitince çalışır.")
    arka.add_task(analiz_kuyrugu.zamanlanmis_calistir)
    return {"baslatildi": True}
