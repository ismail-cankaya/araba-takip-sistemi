"""Telegram/push mesajlarındaki linklerin tabanı.

`.env` içindeki WEB_BASE_URL yerel değilse (ör. Tailscale adresi) o kullanılır. Değilse arayüzün aynı ağdaki bir
cihazdan (telefon) en son açıldığı adres öğrenilir: web sunucusu her API isteğine `X-Arayuz-Adresi` başlığı ekler.
Yalnız yerel ağ / Tailscale adresleri kabul edilir; böylece sahte bir Host başlığı linkleri dışarıya yönlendiremez.
"""

import ipaddress
import logging
import re
import threading
import time

from sqlalchemy.orm import Session

from app.config import ayarlar
from app.models import SistemAnahtari

log = logging.getLogger(__name__)

ANAHTAR = "web_adresi"
_YEREL_HOSTLAR = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}
_AGLAR = [ipaddress.ip_network(a) for a in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")]
_AD = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$")
_ONBELLEK_SURE = 60.0

_onbellek: tuple[float, str | None] | None = None
_son_yazilan: str | None = None


def _ayir(host: str) -> tuple[str, int | None] | None:
    """'ad:port' → (ad, port); geçersizse None. IPv6 köşeli parantezli olabilir."""
    m = re.fullmatch(r"\[([0-9a-fA-F:]+)\](?::(\d{1,5}))?|([^:\[\]]+)(?::(\d{1,5}))?", host.strip())
    if not m:
        return None
    ad = (m.group(1) or m.group(3) or "").lower()
    port = m.group(2) or m.group(4)
    if port is not None and not 0 < int(port) < 65536:
        return None
    return ad, int(port) if port else None


def _yerel_mi(url: str) -> bool:
    ayrik = _ayir(re.sub(r"^https?://", "", url).split("/")[0])
    return ayrik is None or ayrik[0] in _YEREL_HOSTLAR


def arayuz_adresi(host: str) -> str | None:
    """Tarayıcının kullandığı Host başlığından link tabanı; yerel ağ dışı ya da bu bilgisayarın kendisiyse None."""
    ayrik = _ayir(host or "")
    if not ayrik or ayrik[0] in _YEREL_HOSTLAR:
        return None
    ad, port = ayrik
    ek = f":{port}" if port else ""
    if ad.endswith(".ts.net") and _AD.match(ad):
        return f"https://{ad}{ek}"  # tailscale serve yalnız HTTPS sunar
    if ad.endswith(".local") and _AD.match(ad):
        return f"http://{ad}{ek}"
    try:
        ip = ipaddress.ip_address(ad)
    except ValueError:
        return None
    if ip.version == 4 and any(ip in ag for ag in _AGLAR):
        return f"http://{ad}{ek}"
    return None


def ogren(session: Session, host: str) -> None:
    global _son_yazilan
    adres = arayuz_adresi(host)
    if not adres or adres == _son_yazilan:
        return
    kayit = session.get(SistemAnahtari, ANAHTAR)
    if kayit is None:
        session.add(SistemAnahtari(ad=ANAHTAR, deger=adres))
    elif kayit.deger != adres:
        kayit.deger = adres
    session.commit()
    _son_yazilan = adres
    onbellegi_temizle()


def arka_planda_ogren(host: str) -> None:
    """API isteğini bekletmeden yazar; aynı adres tekrar geldiğinde veritabanına gidilmez."""
    if not arayuz_adresi(host) or arayuz_adresi(host) == _son_yazilan:
        return

    def yaz() -> None:
        from app.db import SessionLocal
        try:
            with SessionLocal() as s:
                ogren(s, host)
        except Exception:
            log.exception("arayüz adresi kaydedilemedi")

    threading.Thread(target=yaz, daemon=True).start()


def onbellegi_temizle() -> None:
    global _onbellek
    _onbellek = None


def _ogrenilen(session: Session | None) -> str | None:
    global _onbellek
    if _onbellek and time.monotonic() - _onbellek[0] < _ONBELLEK_SURE:
        return _onbellek[1]
    try:
        if session is not None:
            kayit = session.get(SistemAnahtari, ANAHTAR)
        else:
            from app.db import SessionLocal
            with SessionLocal() as s:
                kayit = s.get(SistemAnahtari, ANAHTAR)
        deger = kayit.deger if kayit else None
    except Exception:
        log.exception("arayüz adresi okunamadı")
        deger = None
    _onbellek = (time.monotonic(), deger)
    return deger


def web_adresi(session: Session | None = None) -> str:
    ayar = ayarlar.web_base_url.rstrip("/")
    if not _yerel_mi(ayar):
        return ayar
    return _ogrenilen(session) or ayar
