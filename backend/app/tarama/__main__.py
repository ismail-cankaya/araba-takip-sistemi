"""Tarama işçisi: `python -m app.tarama`. Sıradaki işi alır, yürütür; iş yoksa 5 sn bekler."""

import logging
import signal
import time
from datetime import datetime, timezone
from pathlib import Path

from app.config import ayarlar
from app.db import SessionLocal
from app.tarama import sira
from app.tarama.ayarlar import oturum_yaz
from app.tarama.isci import Ortam, isi_calistir
from app.tarama.playwright_tarayici import PlaywrightTarayici

log = logging.getLogger("tarama")
BOSTA_BEKLEME = 5


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


def _dur(*_):
    raise SystemExit(0)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    signal.signal(signal.SIGTERM, _dur)
    eposta, sifre = ayarlar.sahibinden_eposta or None, ayarlar.sahibinden_sifre or None
    with SessionLocal() as s:
        kapanan = sira.yarim_kalanlari_kapat(s, _simdi())
        oturum_yaz(s, "sahibinden", bilgiler_var=bool(eposta and sifre))
        s.commit()
    if kapanan:
        log.info("yarım kalan %s iş hataya çevrildi", kapanan)
    tarayici = PlaywrightTarayici(ayarlar.tarayici_profil, Path(ayarlar.okuyucular_js).read_text(encoding="utf-8"))
    log.info("tarama işçisi hazır")
    try:
        while True:
            with SessionLocal() as s:
                is_ = sira.siradakini_al(s, _simdi())
                s.commit()
                is_id = is_.id if is_ else None
            if is_id is None:
                time.sleep(BOSTA_BEKLEME)
                continue
            log.info("iş %s başladı", is_id)
            with SessionLocal() as s:
                isi_calistir(Ortam(session=s, tarayici=tarayici, bekle=time.sleep, simdi=_simdi,
                                   eposta=eposta, sifre=sifre), is_id)
            log.info("iş %s bitti", is_id)
    finally:
        tarayici.durdur()


if __name__ == "__main__":
    main()
