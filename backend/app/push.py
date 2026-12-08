"""Web push: PWA'ya abone olan cihazlara bildirim (VAPID anahtarı veritabanında)."""
import json
import logging
from datetime import datetime, timezone

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid
from py_vapid.utils import b64urlencode
from pywebpush import WebPushException, webpush
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import ayarlar
from app.models import PushAboneligi, SistemAnahtari

log = logging.getLogger(__name__)
ANAHTAR = "vapid_ozel_pem"


def _vapid(session: Session) -> Vapid:
    kayit = session.get(SistemAnahtari, ANAHTAR)
    if kayit is None:
        v = Vapid()
        v.generate_keys()
        kayit = SistemAnahtari(ad=ANAHTAR, deger=v.private_pem().decode())
        session.add(kayit)
        session.flush()
    return Vapid.from_pem(kayit.deger.encode())


def acik_anahtar(session: Session) -> str:
    v = _vapid(session)
    return b64urlencode(v.public_key.public_bytes(serialization.Encoding.X962,
                                                  serialization.PublicFormat.UncompressedPoint))


def abone_ol(session: Session, endpoint: str, p256dh: str, auth: str) -> None:
    a = session.scalar(select(PushAboneligi).where(PushAboneligi.endpoint == endpoint))
    if a is None:
        a = PushAboneligi(endpoint=endpoint)
        session.add(a)
    a.p256dh, a.auth, a.zaman = p256dh, auth, datetime.now(timezone.utc)
    session.flush()


def abonelikten_cik(session: Session, endpoint: str) -> None:
    session.execute(delete(PushAboneligi).where(PushAboneligi.endpoint == endpoint))
    session.flush()


def gonder(session: Session, baslik: str, govde: str, url: str = "/ilanlar") -> int:
    """Tüm abonelere gönderir; gönderilen sayısını döner. Kalıcı olarak geçersiz abonelikleri siler."""
    abonelikler = list(session.scalars(select(PushAboneligi)))
    if not abonelikler:
        return 0
    v = _vapid(session)
    veri = json.dumps({"baslik": baslik, "govde": govde, "url": url}, ensure_ascii=False)
    gonderilen = 0
    for a in abonelikler:
        try:
            webpush({"endpoint": a.endpoint, "keys": {"p256dh": a.p256dh, "auth": a.auth}}, data=veri,
                    vapid_private_key=v, vapid_claims={"sub": ayarlar.vapid_konu}, ttl=86400, timeout=15)
            gonderilen += 1
        except WebPushException as e:
            kod = getattr(e.response, "status_code", None)
            if kod in (404, 410):
                session.delete(a)
            else:
                log.warning("Push gönderilemedi: %s", kod)
        except Exception as e:  # ağ hatası vb.; diğer abonelere devam
            log.warning("Push gönderilemedi: %s", type(e).__name__)
    session.flush()
    return gonderilen
