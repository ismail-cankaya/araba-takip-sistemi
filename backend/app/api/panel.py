"""Ana sayfa özeti: yeni / düşen / fırsat sayıları, en iyi fırsatlar, son taramalar ve tarama durumu."""

from datetime import datetime, timezone

from apscheduler.triggers.cron import CronTrigger
from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app import hasar, risk, rozetler
from app.api.ilanlar import _ilk_fiyatlar, durum_kosulu, ozetle
from app.api.taramalar import _cikti
from app.config import ayarlar
from app.db import get_session
from app.models import Arama, Degerleme, Ilan, IlanDetayi, TaramaIsi
from app.ozet import FIRSAT_SINIRI
from app.piyasa import KALKTI
from app.semalar import PanelCikti, PanelFirsati, Rozet, SonrakiTarama
from app.tarama import sira
from app.tarama.ayarlar import ProgramSatiri
from app.zamanlayici import GUNLER

router = APIRouter(prefix="/api/panel", tags=["panel"])
FIRSAT_ADET = 10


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

    # Fırsatlar: yayında, detayı taranmış ve hasar durumu bilinen; aynı araçtan tek ilan, en ucuz en üstte.
    adaylar = session.execute(
        temel.where(Degerleme.sapma_yuzde <= FIRSAT_SINIRI, Ilan.detay_zamani.is_not(None),
                    or_(Ilan.hasar.is_not(None), Ilan.risk.is_not(None)), Ilan.satildi.is_not(True), Ilan.son_gorulme >= simdi - KALKTI)
        .options(selectinload(Ilan.fiyatlar)).order_by(Degerleme.sapma_yuzde, Ilan.id).limit(FIRSAT_ADET * 5)).all()
    # aynı araç: eşleştirilmiş (arac_id) ya da henüz eşleşmemiş ama her özelliği aynı iki ilan
    secilen, gorulen = [], set()
    for i, d in adaylar:
        anahtarlar = {("ozellik", i.marka_anahtar, i.model_anahtar, i.model_adi, i.yil, i.km, i.son_fiyat, i.il)}
        if i.arac_id is not None:
            anahtarlar.add(("arac", i.arac_id))
        if not rozetler.hasar_biliniyor(risk.etkin_hasar(i)) or anahtarlar & gorulen:
            continue
        gorulen |= anahtarlar
        secilen.append((i, d))
        if len(secilen) == FIRSAT_ADET:
            break
    bulgular = dict(session.execute(select(IlanDetayi.ilan_id, IlanDetayi.bulgular)
                                    .where(IlanDetayi.ilan_id.in_([i.id for i, _ in secilen]))).all())
    firsatlar = [PanelFirsati(**o.model_dump(), rozetler=[Rozet(**r) for r in rozetler.ilan_rozetleri(i, bulgular.get(i.id))])
                 for (i, _), o in zip(secilen, ozetle(session, secilen, hasar_tercihi=hasar_tercihi))]

    eksik = session.scalar(select(func.count()).select_from(Ilan).where(
        Ilan.detay_zamani.is_(None), Ilan.son_gorulme >= simdi - KALKTI,
        Ilan.ilgilenmiyorum.is_not(True), Ilan.satildi.is_not(True))) or 0
    tarama = select(TaramaIsi, Arama.ad).outerjoin(Arama, Arama.id == TaramaIsi.arama_id)
    aktif = session.execute(tarama.where(TaramaIsi.durum.in_(sira.AKTIF))
                            .order_by(TaramaIsi.planlanan, TaramaIsi.id).limit(1)).first()
    son = session.execute(tarama.where(TaramaIsi.durum.notin_(sira.AKTIF))
                          .order_by(func.coalesce(TaramaIsi.bitis, TaramaIsi.planlanan).desc(), TaramaIsi.id.desc())
                          .limit(5)).all()
    return PanelCikti(
        yeni_sayisi=sayi("yeni"), dusen_sayisi=sayi("dusen"), firsat_sayisi=sayi("firsat"),
        firsatlar=firsatlar, eksik_detay_sayisi=eksik, son_taramalar=[_cikti(*s) for s in son],
        aktif_tarama=_cikti(*aktif) if aktif else None,
        sonraki_tarama=_sonraki(session, simdi),
    )
