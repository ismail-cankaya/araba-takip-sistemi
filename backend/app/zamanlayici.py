"""Zamanlanmış işler: hatırlatmalar, otomatik tarama programı, gece değerlemesi, günlük özet."""

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.base import BaseScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import func, select

from app.config import ayarlar
from app.models import Arama, Yakalama

log = logging.getLogger(__name__)
ONEK = "hatirlatma-"


def hatirlatmalari_yenile(scheduler: BaseScheduler, aramalar: list[Arama]) -> list[str]:
    """Eski hatırlatma işlerini siler, verilen aramalar için yenilerini kurar; iş kimliklerini döndürür."""
    for is_ in scheduler.get_jobs():
        if is_.id.startswith(ONEK):
            scheduler.remove_job(is_.id)
    kimlikler = []
    for arama in aramalar:
        if not (arama.aktif and arama.bildirim) or arama.otomatik:
            continue
        for saat in arama.saatler or []:
            ss, dd = saat.split(":")
            kimlik = f"{ONEK}{arama.id}-{ss}{dd}"
            scheduler.add_job(
                hatirlatma_gonder, CronTrigger(hour=int(ss), minute=int(dd), timezone=ayarlar.saat_dilimi),
                id=kimlik, args=[arama.id], replace_existing=True, misfire_grace_time=3600, coalesce=True,
            )
            kimlikler.append(kimlik)
    return kimlikler


def hatirlatma_gonder(arama_id: int) -> None:
    from app.api.aramalar import arabam_linkleri
    from app.bildirim import gonder, hatirlatma_metni
    from app.db import SessionLocal

    with SessionLocal() as s:
        arama = s.get(Arama, arama_id)
        if arama is None or not (arama.aktif and arama.bildirim):
            return
        son = s.scalar(select(func.max(Yakalama.zaman)).where(
            Yakalama.arama_id == arama_id, Yakalama.durum == "tamam"))
        linkler = arabam_linkleri(s, arama) + list((arama.linkler or {}).get("sahibinden", []))
        gonder(hatirlatma_metni(arama, linkler, son, datetime.now(timezone.utc)))


# Uygulama çalışırken kullanılan zamanlayıcı (main.py başlatır).
calisan: BaseScheduler | None = None


def yenile_hepsi() -> None:
    """Aramalar değişince çağrılır; zamanlayıcı çalışmıyorsa (testler) hiçbir şey yapmaz."""
    if calisan is None:
        return
    from app.db import SessionLocal

    with SessionLocal() as s:
        aramalar = list(s.scalars(select(Arama)))
        hatirlatmalari_yenile(calisan, aramalar)
        tarama_islerini_yenile(calisan, aramalar)


def gece_degerleme() -> None:
    from app import arac, degerleme
    from app.db import SessionLocal

    with SessionLocal() as s:
        birlesen = arac.hepsini_eslestir(s)
        log.info("gece eşleştirmesi: %s ilan aynı araca bağlandı", birlesen)
        adet = degerleme.degerle(s)
        s.commit()
    log.info("gece değerlemesi: %s ilan", adet)


def gece_isini_kur(scheduler: BaseScheduler) -> None:
    scheduler.add_job(gece_degerleme, CronTrigger(hour=4, minute=0), id="degerleme-gece", replace_existing=True)


OZET_ISI = "gunluk-ozet"


def gunluk_ozet_gonder() -> None:
    from zoneinfo import ZoneInfo

    from app import ozet
    from app.db import SessionLocal

    simdi = datetime.now(timezone.utc)
    with SessionLocal() as s:
        o = ozet.olustur(s, simdi.astimezone(ZoneInfo(ayarlar.saat_dilimi)).date(), simdi, gonder=True)
        s.commit()
        log.info("günlük özet: %s, gönderildi=%s", o.tarih, o.gonderildi)


def ozet_isini_kur(scheduler: BaseScheduler) -> None:
    """GUNLUK_OZET_SAATI boşsa işi kaldırır; doluysa her gün o saatte özet gönderir."""
    if scheduler.get_job(OZET_ISI):
        scheduler.remove_job(OZET_ISI)
    if not ayarlar.gunluk_ozet_saati:
        return
    ss, dd = ayarlar.gunluk_ozet_saati.split(":")
    scheduler.add_job(gunluk_ozet_gonder, CronTrigger(hour=int(ss), minute=int(dd), timezone=ayarlar.saat_dilimi),
                      id=OZET_ISI, replace_existing=True, misfire_grace_time=3600, coalesce=True)


TARAMA_ONEK = "tarama-"
KACAN_ISI = "tarama-kacan"
GUNLER = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def tarama_islerini_yenile(scheduler: BaseScheduler, aramalar: list[Arama]) -> list[str]:
    """Otomatik taraması açık aramaların program satırları için zamanlanmış işleri yeniden kurar."""
    from app.tarama.ayarlar import ProgramSatiri

    for is_ in scheduler.get_jobs():
        if is_.id.startswith(TARAMA_ONEK) and is_.id != KACAN_ISI:
            scheduler.remove_job(is_.id)
    kimlikler = []
    for arama in aramalar:
        if not (arama.aktif and arama.otomatik):
            continue
        for no, ham in enumerate(arama.program or []):
            satir = ProgramSatiri.model_validate(ham)
            ss, dd = satir.saat.split(":")
            kimlik = f"{TARAMA_ONEK}{arama.id}-{no}"
            scheduler.add_job(
                program_tetikle,
                CronTrigger(day_of_week=",".join(GUNLER[g] for g in satir.gunler), hour=int(ss), minute=int(dd),
                            timezone=ayarlar.saat_dilimi),
                id=kimlik, args=[arama.id, no], replace_existing=True, misfire_grace_time=3600, coalesce=True,
            )
            kimlikler.append(kimlik)
    return kimlikler


def program_tetikle(arama_id: int, satir_no: int) -> None:
    from app.db import SessionLocal
    from app.tarama import sira
    from app.tarama.ayarlar import ProgramSatiri

    with SessionLocal() as s:
        arama = s.get(Arama, arama_id)
        if arama is None or not (arama.aktif and arama.otomatik) or satir_no >= len(arama.program or []):
            return
        satir = ProgramSatiri.model_validate(arama.program[satir_no])
        for site in satir.siteler:
            try:
                sira.is_ekle(s, arama, site, satir.mod, "program", datetime.now(timezone.utc))
            except sira.EklenemezHatasi as e:
                log.info("programlı tarama eklenmedi (%s, %s): %s", arama.ad, site, e)
        s.commit()


def kacanlari_kontrol() -> None:
    from app.db import SessionLocal
    from app.tarama import sira

    with SessionLocal() as s:
        eklenen = sira.kacanlari_ekle(s, list(s.scalars(select(Arama))), datetime.now(timezone.utc))
        s.commit()
    if eklenen:
        log.info("kaçan %s tarama sıraya eklendi", len(eklenen))


def kacan_isini_kur(scheduler: BaseScheduler) -> None:
    from apscheduler.triggers.interval import IntervalTrigger

    scheduler.add_job(kacanlari_kontrol, IntervalTrigger(minutes=15), id=KACAN_ISI, replace_existing=True,
                      coalesce=True)


ANALIZ_ISI = "analiz-kuyrugu"


def analiz_isini_kur(scheduler: BaseScheduler) -> None:
    """OTOMATIK_ANALIZ açıksa analiz kuyruğu 15 dakikada bir çalışır (tek örnek, kaçan çalışmalar birleşir)."""
    from apscheduler.triggers.interval import IntervalTrigger

    from app import analiz_kuyrugu
    if scheduler.get_job(ANALIZ_ISI):
        scheduler.remove_job(ANALIZ_ISI)
    if not ayarlar.otomatik_analiz:
        return
    scheduler.add_job(analiz_kuyrugu.zamanlanmis_calistir, IntervalTrigger(minutes=15), id=ANALIZ_ISI,
                      replace_existing=True, max_instances=1, coalesce=True, misfire_grace_time=600)
