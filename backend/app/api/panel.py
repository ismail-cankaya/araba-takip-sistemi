"""Ana sayfa özeti: yeni / düşen / fırsat sayıları, kısa listeler ve tarama durumu."""

from datetime import datetime, timezone

from apscheduler.triggers.cron import CronTrigger
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app import hasar
from app.api.ilanlar import _ilk_fiyatlar, durum_kosulu, ozetle
from app.api.taramalar import _cikti
from app.config import ayarlar
from app.db import get_session
from app.models import Arama, Degerleme, Ilan, TaramaIsi
from app.semalar import PanelCikti, SonrakiTarama
from app.tarama import sira
from app.tarama.ayarlar import ProgramSatiri
from app.zamanlayici import GUNLER

router = APIRouter(prefix="/api/panel", tags=["panel"])


def _sonraki(session: Session, simdi: datetime) -> SonrakiTarama | None:
    en_yakin = None
    for a in session.scalars(select(Arama).where(Arama.aktif.is_(True), Arama.otomatik.is_(True))):
        for ham in a.program or []:
            satir = ProgramSatiri.model_validate(ham)
            ss, dd = satir.saat.split(":")
            zaman = CronTrigger(day_of_week=",".join(GUNLER[g] for g in satir.gunler), hour=int(ss),
                                minute=int(dd), timezone=ayarlar.saat_dilimi).get_next_fire_time(None, simdi)
            if zaman and (en_yakin is None or zaman < en_yakin.zaman):
                en_yakin = SonrakiTarama(arama_adi=a.ad, zaman=zaman, mod=satir.mod)
    return en_yakin


@router.get("", response_model=PanelCikti)
def panel(session: Session = Depends(get_session)):
    simdi = datetime.now(timezone.utc)
    ilk = _ilk_fiyatlar()
    temel = (select(Ilan, Degerleme).join(ilk, ilk.c.ilan_id == Ilan.id)
             .outerjoin(Degerleme, Degerleme.ilan_id == Ilan.id).where(Ilan.ilgilenmiyorum.is_(False)))
    hasar_tercihi = hasar.tercih_getir(session)
    gizli = hasar.gizli_idler(session, hasar_tercihi)
    if gizli:
        temel = temel.where(Ilan.id.notin_(gizli))

    def sayi(durum) -> int:
        return session.scalar(select(func.count()).select_from(
            temel.where(durum_kosulu(durum, ilk, simdi)).subquery())) or 0

    def liste(durum, sira_ifadesi, adet):
        return session.execute(temel.where(durum_kosulu(durum, ilk, simdi)).options(selectinload(Ilan.fiyatlar))
                               .order_by(*sira_ifadesi).limit(adet)).all()

    dusus = (ilk.c.ilk_fiyat - Ilan.son_fiyat) * 1.0 / ilk.c.ilk_fiyat
    dusenler = liste("dusen", [dusus.desc(), Ilan.id], 5)
    yeniler = liste("yeni", [Ilan.ilk_gorulme.desc(), Ilan.id.desc()], 8)
    aktif = session.execute(select(TaramaIsi, Arama.ad).outerjoin(Arama, Arama.id == TaramaIsi.arama_id)
                            .where(TaramaIsi.durum.in_(sira.AKTIF))
                            .order_by(TaramaIsi.planlanan, TaramaIsi.id).limit(1)).first()
    return PanelCikti(
        yeni_sayisi=sayi("yeni"), dusen_sayisi=sayi("dusen"), firsat_sayisi=sayi("firsat"),
        dusenler=ozetle(session, dusenler, hasar_tercihi=hasar_tercihi),
        yeniler=ozetle(session, yeniler, hasar_tercihi=hasar_tercihi),
        aktif_tarama=_cikti(*aktif) if aktif else None,
        sonraki_tarama=_sonraki(session, simdi),
    )
