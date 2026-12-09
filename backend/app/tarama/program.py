"""Program satırlarının zaman hesapları (saf fonksiyonlar)."""

from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.tarama.ayarlar import GenelTaramaAyarlari, ProgramSatiri

KACAN_PENCERE = timedelta(hours=12)


def _saat(metin: str) -> time:
    ss, dd = metin.split(":")
    return time(int(ss), int(dd))


def son_planlanan(satir: ProgramSatiri, simdi: datetime, tz: str,
                  pencere: timedelta = KACAN_PENCERE) -> datetime | None:
    """`simdi`'den önceki ya da ona eşit, `pencere` içindeki en son program anı (UTC)."""
    bolge = ZoneInfo(tz)
    yerel = simdi.astimezone(bolge)
    saat = _saat(satir.saat)
    for geri in range(0, 8):
        gun = (yerel - timedelta(days=geri)).date()
        if gun.weekday() not in satir.gunler:
            continue
        an = datetime.combine(gun, saat, tzinfo=bolge)
        if an > yerel:
            continue
        return an.astimezone(timezone.utc) if yerel - an <= pencere else None
    return None


def sessiz_mi(an: datetime, genel: GenelTaramaAyarlari, tz: str) -> bool:
    """Yerel saat [başlangıç, bitiş) aralığında mı; başlangıç == bitiş ise hiçbir zaman."""
    bas, bit = _saat(genel.sessiz_baslangic), _saat(genel.sessiz_bitis)
    if bas == bit:
        return False
    t = an.astimezone(ZoneInfo(tz)).time()
    if bas < bit:
        return bas <= t < bit
    return t >= bas or t < bit
