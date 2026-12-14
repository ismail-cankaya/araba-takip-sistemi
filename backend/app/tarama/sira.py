"""Tarama iş sırası: ekleme kuralları, işçinin iş alması, kaçan programlı taramalar."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.config import ayarlar
from app.models import Arama, TaramaIsi
from app.tarama.ayarlar import ProgramSatiri, etkin_ayarlar
from app.tarama.program import sessiz_mi, son_planlanan

AKTIF = ("bekliyor", "calisiyor", "kullanici_bekleniyor")
SITE_ADI = {"arabam": "arabam.com", "sahibinden": "sahibinden.com"}


class EklenemezHatasi(Exception):
    """İş sıraya eklenemedi; mesaj kullanıcıya gösterilir."""


class AralikHatasi(EklenemezHatasi):
    """Aynı arama + site kısa süre önce tarandı; elle taramada `zorla` ile geçilebilir."""


def is_ekle(session: Session, arama: Arama | None, site: str, mod: str, tetikleyen: str, simdi: datetime,
            zorla: bool = False) -> TaramaIsi:
    genel = etkin_ayarlar(session, arama)
    site_adi = SITE_ADI.get(site, site)
    if not genel.siteler.get(site, False):
        raise EklenemezHatasi(f"{site_adi} taraması {'bu aramanın ayarlarında' if arama else 'ayarlarda'} kapalı")
    arama_id = arama.id if arama else None
    aktif = session.scalar(select(TaramaIsi.id).where(
        TaramaIsi.site == site, TaramaIsi.durum.in_(AKTIF),
        TaramaIsi.arama_id == arama_id if arama_id is not None else TaramaIsi.mod == "giris").limit(1))
    if aktif is not None:
        raise EklenemezHatasi(f"Bu {'arama' if arama else 'giriş'} için {site_adi} işi zaten sırada")
    if arama is not None and mod != "eksik":  # eksik detay işi liste taramadığı için aralık kuralı yok
        if tetikleyen != "elle" and sessiz_mi(simdi, genel, ayarlar.saat_dilimi):
            raise EklenemezHatasi("Sessiz saatlerde programlı tarama yapılmaz")
        son = session.scalar(select(func.max(TaramaIsi.bitis)).where(
            TaramaIsi.arama_id == arama_id, TaramaIsi.site == site, TaramaIsi.durum == "bitti",
            TaramaIsi.mod != "eksik"))
        if son is not None and not zorla and simdi - son < timedelta(hours=genel.en_az_aralik_saat):
            saat = (simdi - son).total_seconds() / 3600
            raise AralikHatasi(f"Bu arama {site_adi} için {saat:.1f} saat önce tarandı "
                               f"(en az {genel.en_az_aralik_saat:g} saat aralık)")
    i = TaramaIsi(arama_id=arama_id, site=site, mod=mod, tetikleyen=tetikleyen, durum="bekliyor",
                  planlanan=simdi, devam_istendi=False, iptal_istendi=False)
    session.add(i)
    session.flush()
    return i


def siradakini_al(session: Session, simdi: datetime) -> TaramaIsi | None:
    i = session.scalar(select(TaramaIsi).where(TaramaIsi.durum == "bekliyor")
                       .order_by(TaramaIsi.planlanan, TaramaIsi.id).limit(1).with_for_update(skip_locked=True))
    if i is not None:
        i.durum, i.baslangic = "calisiyor", simdi
        session.flush()
    return i


def bitir(session: Session, is_: TaramaIsi, durum: str, simdi: datetime, sebep: str | None = None) -> None:
    is_.durum, is_.bitis = durum, simdi
    if sebep is not None:
        is_.sebep = sebep
    session.flush()


def yarim_kalanlari_kapat(session: Session, simdi: datetime) -> int:
    sonuc = session.execute(update(TaramaIsi).where(TaramaIsi.durum.in_(("calisiyor", "kullanici_bekleniyor")))
                            .values(durum="hata", sebep="İşçi yeniden başladı", bitis=simdi))
    session.flush()
    return sonuc.rowcount


def bugun_kullanilan(session: Session, site: str, simdi: datetime, tz: str) -> tuple[int, int]:
    bolge = ZoneInfo(tz)
    gun_basi = datetime.combine(simdi.astimezone(bolge).date(), datetime.min.time(), tzinfo=bolge)
    sayfa, detay = session.execute(select(
        func.coalesce(func.sum(TaramaIsi.sayfa_sayisi), 0), func.coalesce(func.sum(TaramaIsi.detay_acilan), 0),
    ).where(TaramaIsi.site == site, TaramaIsi.baslangic >= gun_basi)).one()
    return int(sayfa), int(detay)


def kacanlari_ekle(session: Session, aramalar: list[Arama], simdi: datetime) -> list[TaramaIsi]:
    """Program anı geçmiş (son 12 saat) ama o andan sonra işi olmayan arama + site için birer iş ekler."""
    eklenen = []
    for arama in aramalar:
        if not (arama.aktif and arama.otomatik):
            continue
        anlar: dict[str, list[tuple[datetime, str]]] = {}
        for ham in arama.program or []:
            satir = ProgramSatiri.model_validate(ham)
            an = son_planlanan(satir, simdi, ayarlar.saat_dilimi)
            if an is not None:
                for site in satir.siteler:
                    anlar.setdefault(site, []).append((an, satir.mod))
        for site, liste in anlar.items():
            son_is = session.scalar(select(func.max(TaramaIsi.planlanan)).where(
                TaramaIsi.arama_id == arama.id, TaramaIsi.site == site, TaramaIsi.mod != "eksik"))
            kacan = [mod for an, mod in liste if son_is is None or an > son_is]
            if not kacan:
                continue
            try:
                eklenen.append(is_ekle(session, arama, site, "detayli" if "detayli" in kacan else "hizli",
                                       "kacan", simdi))
            except EklenemezHatasi:
                pass
    return eklenen
