"""Otomatik analiz (Aşama 6): fotoğraf analizi, eski sürümlü açıklama analizleri ve risk profilleri.

Kuyruk ayrı bir tablo değildir; bekleyen iş veriden okunur:
- fotoğraf: ilanın aktif fotoğraflarından analiz bekleyen ya da eski sürümle analiz edilmiş olanlar,
- açıklama: saklanan ham metni olan ama analiz sürümü eski olan ilanlar (metin modeliyle yeniden),
- risk: profil sürümü eski olanlar (model gerekmez, hızlı).
Öncelik: yayındaki ve yakında detayı taranmış ilanlar önce; kalkmış, ilgilenilmeyen ve satılan ilanlar sonra
(geriye dönük, düşük öncelik). Tarama sürerken çalışmaz: metin ve görsel model ekran kartına birlikte sığmıyor ve
tarama açıklama analizinde metin modelini kullanıyor. Görsel ya da metin model kapalıysa o çalışma durur.
"""

import logging
import time
from datetime import datetime, timezone

from sqlalchemy import Integer, and_, case, cast, exists, func, or_, select
from sqlalchemy.orm import Session

from app import aciklama, fotograf, risk
from app.models import AciklamaSurumu, Ilan, IlanDetayi, IlanFotografi, TaramaIsi
from app.piyasa import KALKTI
from app.tarama import sira

log = logging.getLogger(__name__)
SURE_DK = 12  # bir çalışmanın süre bütçesi; zamanlayıcı 15 dakikada bir çağırır
RISK_PARTI = 500

son_calisma: dict | None = None
_calisiyor = False


def _foto_bekliyor():
    return and_(IlanFotografi.aktif.is_(True),
                or_(IlanFotografi.durum == "bekliyor",
                    and_(IlanFotografi.durum == "tamam", IlanFotografi.surum < fotograf.SURUM)))


def _oncelik(simdi: datetime):
    """0: yayında ve ilgilenilen; 1: geriye dönük (kalkmış, ilgilenilmeyen, satılan)."""
    return case((and_(Ilan.son_gorulme >= simdi - KALKTI, Ilan.ilgilenmiyorum.is_not(True),
                      Ilan.satildi.is_not(True)), 0), else_=1)


def foto_sirasi(session: Session, simdi: datetime, adet: int = 50) -> list[int]:
    return list(session.scalars(
        select(Ilan.id).where(exists().where(IlanFotografi.ilan_id == Ilan.id, _foto_bekliyor()))
        .order_by(_oncelik(simdi), Ilan.detay_zamani.desc().nulls_last(), Ilan.id.desc()).limit(adet)))


def _aciklama_eski():
    """Analiz sürümü eski ve ham metni saklanmış (yeniden analiz edilebilir) açıklamalar."""
    return and_(func.coalesce(cast(IlanDetayi.alanlar["surum"].astext, Integer), 1) < aciklama.SURUM,
                exists().where(AciklamaSurumu.ilan_id == IlanDetayi.ilan_id))


def aciklama_sirasi(session: Session, simdi: datetime, adet: int = 50) -> list[int]:
    return list(session.scalars(
        select(Ilan.id).join(IlanDetayi, IlanDetayi.ilan_id == Ilan.id)
        .where(_aciklama_eski())
        .order_by(_oncelik(simdi), Ilan.detay_zamani.desc().nulls_last(), Ilan.id.desc()).limit(adet)))


def _risk_eski():
    """Profili eski sürümlü olanlar ile hasar verisi olduğu hâlde profili hiç hesaplanmamış olanlar."""
    veri_var = or_(Ilan.site_hasar.is_not(None), exists().where(IlanDetayi.ilan_id == Ilan.id))
    return or_(and_(Ilan.risk.is_not(None), func.coalesce(cast(Ilan.risk["surum"].astext, Integer), 0) < risk.SURUM),
               and_(Ilan.risk.is_(None), veri_var))


def durum(session: Session) -> dict:
    return {
        "fotograf_ilan": session.scalar(select(func.count(func.distinct(IlanFotografi.ilan_id))).where(_foto_bekliyor())) or 0,
        "fotograf": session.scalar(select(func.count()).select_from(IlanFotografi).where(_foto_bekliyor())) or 0,
        "aciklama": session.scalar(select(func.count()).select_from(IlanDetayi).where(_aciklama_eski())) or 0,
        "risk": session.scalar(select(func.count()).select_from(Ilan).where(_risk_eski())) or 0,
        "calisiyor": _calisiyor or fotograf.calisiyor_mu(), "son_calisma": son_calisma,
    }


def tarama_suruyor(session: Session) -> bool:
    return session.scalar(select(func.count()).select_from(TaramaIsi).where(TaramaIsi.durum.in_(sira.AKTIF))) > 0


def _risk_yenile(session: Session) -> int:
    ilanlar = list(session.scalars(select(Ilan).where(_risk_eski()).limit(RISK_PARTI)))
    for i in ilanlar:
        risk.guncelle(session, i)
    session.commit()
    return len(ilanlar)


def calistir(session: Session, sure_dk: float = SURE_DK, simdi: datetime | None = None) -> dict:
    """Bir çalışma: önce risk profilleri, sonra açıklamalar, sonra fotoğraflar; süre bitince ya da model
    kapalıysa durur. Sonuç `son_calisma`ya da yazılır."""
    global son_calisma, _calisiyor
    simdi = simdi or datetime.now(timezone.utc)
    sonuc = {"baslangic": simdi.isoformat(), "risk": 0, "aciklama": 0, "fotograf_ilan": 0, "fotograf": 0,
             "durdu": None}
    if _calisiyor or fotograf.calisiyor_mu():
        sonuc["durdu"] = "başka bir analiz sürüyor"
        return sonuc
    if tarama_suruyor(session):
        sonuc["durdu"] = "tarama sürüyor"
        son_calisma = sonuc
        return sonuc
    _calisiyor = True
    bitis = time.monotonic() + sure_dk * 60
    try:
        sonuc["risk"] = _risk_yenile(session)
        for ilan_id in aciklama_sirasi(session, simdi):
            if time.monotonic() > bitis:
                sonuc["durdu"] = "süre doldu"
                break
            ham = session.scalar(select(AciklamaSurumu.ham_metin).where(AciklamaSurumu.ilan_id == ilan_id)
                                 .order_by(AciklamaSurumu.son_gorulme.desc(), AciklamaSurumu.id.desc()).limit(1))
            d = aciklama.analiz_et(session, session.get(Ilan, ilan_id), ham, simdi)
            session.commit()
            if d.durum == "hata":
                sonuc["durdu"] = f"metin modeli: {d.hata}"
                break
            sonuc["aciklama"] += 1
        if sonuc["durdu"] is None:
            for ilan_id in foto_sirasi(session, simdi):
                if time.monotonic() > bitis:
                    sonuc["durdu"] = "süre doldu"
                    break
                if not fotograf.baslat(ilan_id):
                    sonuc["durdu"] = "başka bir analiz sürüyor"
                    break
                try:
                    r = fotograf.analiz_et(session, ilan_id, simdi)
                finally:
                    fotograf._calisan.discard(ilan_id)
                sonuc["fotograf_ilan"] += 1
                sonuc["fotograf"] += r["analiz_edilen"]
                if r.get("hata"):
                    sonuc["durdu"] = r["hata"]
                    break
    finally:
        _calisiyor = False
        sonuc["bitis"] = datetime.now(timezone.utc).isoformat()
        son_calisma = sonuc
    log.info("otomatik analiz: %s", sonuc)
    return sonuc


def zamanlanmis_calistir() -> None:
    """Zamanlayıcının işi: kendi oturumuyla."""
    with fotograf.oturum_ac() as s:
        calistir(s)
