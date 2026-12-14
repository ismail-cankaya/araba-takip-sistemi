import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app import zamanlayici
from app.api import aciklamalar, analiz, aramalar, hasar, ilanlar, maliyet, meta, ozetler, panel, piyasa, push, taramalar, tercihler, yakalamalar
from app import web_adresi
from app.config import ayarlar

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def omur(_: FastAPI):
    sch = BackgroundScheduler(timezone=ayarlar.saat_dilimi)
    sch.start()
    zamanlayici.calisan = sch
    zamanlayici.yenile_hepsi()
    zamanlayici.gece_isini_kur(sch)
    zamanlayici.ozet_isini_kur(sch)
    zamanlayici.kacanlari_kontrol()
    zamanlayici.kacan_isini_kur(sch)
    zamanlayici.analiz_isini_kur(sch)
    yield
    sch.shutdown(wait=False)
    zamanlayici.calisan = None


app = FastAPI(title="Araba Fiyat Takip", lifespan=omur)
# Eklenti (chrome-extension://) ve yerel arayüz istekleri için.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^(chrome-extension://.*|http://(127\.0\.0\.1|localhost)(:\d+)?)$",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def arayuz_adresini_ogren(request: Request, call_next):
    """Web sunucusu, tarayıcının açtığı adresi bildirir; Telegram linkleri telefonda da açılsın diye öğrenilir."""
    if host := request.headers.get("x-arayuz-adresi"):
        web_adresi.arka_planda_ogren(host)
    return await call_next(request)


for r in (aciklamalar.router, analiz.router, aramalar.router, ilanlar.router, yakalamalar.router, meta.router, piyasa.router,
          maliyet.router, hasar.router, piyasa.satici_router, push.router, ozetler.router, panel.router, tercihler.router, taramalar.router):
    app.include_router(r)
