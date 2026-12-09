"""Aynı aracı birleştirme: yeniden yayınlanan ya da iki sitede duran ilanları tek `Arac` altında toplar.

Otomatik birleştirme yalnızca kesin kuralla yapılır (yanlış birleştirme, kaçırılandan kötüdür); kesin
olmayan benzerler `olasi` ile öneri olarak döner ve kullanıcı elle birleştirir. Kullanıcının ayırdığı çift
(`AracAyrimi`) bir daha otomatik birleşmez.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Arac, AracAyrimi, FiyatGoruntusu, Ilan
from app.normalize import anahtar

KESIN_KM_FARKI = 1000
EN_AZ_KM = 5000
KESIN_ARA = timedelta(days=60)
OLASI_KM_FARKI = 5000
OLASI_KM_ORANI = 0.05
OLASI_ARA = timedelta(days=180)
EN_COK_OLASI = 5


def _celismez(x: str | None, y: str | None) -> bool:
    return not x or not y or anahtar(x) == anahtar(y)


def _ara(a: Ilan, b: Ilan) -> timedelta:
    """İki ilanın görüldüğü dönemler arasındaki boşluk (çakışıyorsa sıfır)."""
    ilk, son = (a, b) if a.ilk_gorulme <= b.ilk_gorulme else (b, a)
    return max(son.ilk_gorulme - ilk.son_gorulme, timedelta(0))


def kesin_mi(a: Ilan, b: Ilan) -> bool:
    return bool(
        a.marka_anahtar and a.marka_anahtar == b.marka_anahtar and a.model_anahtar == b.model_anahtar
        and a.yil is not None and a.yil == b.yil
        and a.yakit and a.yakit == b.yakit and a.vites and a.vites == b.vites
        and a.km is not None and b.km is not None and min(a.km, b.km) >= EN_AZ_KM
        and abs(a.km - b.km) <= KESIN_KM_FARKI
        and a.il and b.il and anahtar(a.il) == anahtar(b.il)
        and _celismez(a.renk, b.renk) and _celismez(a.ilce, b.ilce)
        and _ara(a, b) <= KESIN_ARA
        # aynı sitede aynı anda yayında olan iki benzer ilan farklı araçtır (ör. galerinin iki aynı aracı)
        and (a.kaynak != b.kaynak or _ara(a, b) > timedelta(0))
    )


def olasi_mi(a: Ilan, b: Ilan) -> bool:
    if a.km is None or b.km is None:
        return False
    sinir = max(OLASI_KM_FARKI, OLASI_KM_ORANI * max(a.km, b.km))
    return (abs(a.km - b.km) <= sinir and _ara(a, b) <= OLASI_ARA
            and all(_celismez(getattr(a, k), getattr(b, k)) for k in ("yakit", "vites", "il", "renk")))


def _ayrimli(session: Session, a: int, b: int) -> bool:
    x, y = sorted((a, b))
    return session.get(AracAyrimi, (x, y)) is not None


def _ayni_grupta(a: Ilan, b: Ilan) -> bool:
    return a.arac_id is not None and a.arac_id == b.arac_id


def _benzerler(session: Session, ilan: Ilan) -> list[Ilan]:
    if not ilan.marka_anahtar or not ilan.model_anahtar or ilan.yil is None:
        return []
    return list(session.scalars(select(Ilan).where(
        Ilan.marka_anahtar == ilan.marka_anahtar, Ilan.model_anahtar == ilan.model_anahtar,
        Ilan.yil == ilan.yil, Ilan.id != ilan.id).order_by(Ilan.id)))


def uyeler(session: Session, ilan: Ilan) -> list[Ilan]:
    """İlanın aracına bağlı tüm ilanlar (kendisi dahil), ilk görülme sırasıyla."""
    if ilan.arac_id is None:
        return [ilan]
    return list(session.scalars(select(Ilan).where(Ilan.arac_id == ilan.arac_id)
                                .order_by(Ilan.ilk_gorulme, Ilan.id)))


def kardesler(session: Session, ilan: Ilan) -> list[Ilan]:
    return [i for i in uyeler(session, ilan) if i.id != ilan.id]


def birlestir(session: Session, a: Ilan, b: Ilan, simdi: datetime | None = None) -> None:
    """İki ilanı (ve bağlı oldukları grupları) aynı araç yapar; aralarındaki ayrım kaydını siler."""
    x, y = sorted((a.id, b.id))
    session.execute(delete(AracAyrimi).where(AracAyrimi.ilan_a == x, AracAyrimi.ilan_b == y))
    if _ayni_grupta(a, b):
        return
    if a.arac_id is None and b.arac_id is None:
        yeni = Arac(olusturma=simdi or datetime.now(timezone.utc))
        session.add(yeni)
        session.flush()
        a.arac_id = b.arac_id = yeni.id
    elif a.arac_id is None:
        a.arac_id = b.arac_id
    elif b.arac_id is None:
        b.arac_id = a.arac_id
    else:
        eski = b.arac_id
        for i in session.scalars(select(Ilan).where(Ilan.arac_id == eski)):
            i.arac_id = a.arac_id
        session.flush()
        session.execute(delete(Arac).where(Arac.id == eski))
    session.flush()


def ayir(session: Session, ilan: Ilan, simdi: datetime | None = None) -> None:
    """İlanı aracından çıkarır; diğer ilanlarla bir daha otomatik birleşmemesi için ayrım kaydı yazar."""
    if ilan.arac_id is None:
        return
    simdi = simdi or datetime.now(timezone.utc)
    grup = ilan.arac_id
    digerleri = kardesler(session, ilan)
    for d in digerleri:
        x, y = sorted((ilan.id, d.id))
        if session.get(AracAyrimi, (x, y)) is None:
            session.add(AracAyrimi(ilan_a=x, ilan_b=y, zaman=simdi))
    ilan.arac_id = None
    if len(digerleri) == 1:
        digerleri[0].arac_id = None
    session.flush()
    if len(digerleri) <= 1:
        session.execute(delete(Arac).where(Arac.id == grup))
        session.flush()


def eslestir(session: Session, ilan: Ilan, simdi: datetime | None = None) -> Ilan | None:
    """Araca bağlı olmayan ilanı kesin kuralla önceki bir araca bağlar; eşleştiği en son ilanı döndürür.

    Uyan ilanlar birden çok farklı araca işaret ediyorsa (belirsiz) birleştirmez.
    """
    if ilan.arac_id is not None:
        return None
    adaylar = [b for b in _benzerler(session, ilan) if kesin_mi(ilan, b) and not _ayrimli(session, ilan.id, b.id)]
    gruplar = {("a", b.arac_id) if b.arac_id is not None else ("i", b.id) for b in adaylar}
    if len(gruplar) != 1:
        return None
    hedef = adaylar[0]
    if not all(kesin_mi(ilan, u) and not _ayrimli(session, ilan.id, u.id) for u in uyeler(session, hedef)):
        return None
    birlestir(session, hedef, ilan, simdi)
    return max(kardesler(session, ilan), key=lambda i: (i.son_gorulme, i.id))


def olasi(session: Session, ilan: Ilan) -> list[Ilan]:
    """Kesin olmayan ama aynı araç olabilecek ilanlar (öneri), km farkı en küçükten."""
    sonuc = [b for b in _benzerler(session, ilan)
             if not _ayni_grupta(ilan, b) and olasi_mi(ilan, b) and not _ayrimli(session, ilan.id, b.id)]
    sonuc.sort(key=lambda b: (abs(b.km - ilan.km), b.id))
    return sonuc[:EN_COK_OLASI]


def hepsini_eslestir(session: Session, simdi: datetime | None = None) -> int:
    """Araca bağlı olmayan ilanları ilk görülme sırasıyla yeniden dener; birleştirme sayısını döndürür."""
    adet = 0
    for i in list(session.scalars(select(Ilan).where(Ilan.arac_id.is_(None))
                                  .order_by(Ilan.ilk_gorulme, Ilan.id))):
        if i.arac_id is None and eslestir(session, i, simdi) is not None:
            adet += 1
    return adet


@dataclass
class Gecmis:
    ilk_gorulme: datetime
    ilan_tarihi: date | None
    fiyatlar: list[FiyatGoruntusu]
    ilan_sayisi: int

    def fiyat_listesi(self) -> list[int]:
        return [f.fiyat for f in self.fiyatlar]


def gecmis(session: Session, ilan: Ilan) -> Gecmis:
    """Aracın tüm ilanlarından birleşik fiyat geçmişi ve en erken görülme."""
    grup = uyeler(session, ilan)
    if len(grup) == 1:
        fiyatlar = list(ilan.fiyatlar)
    else:
        fiyatlar = list(session.scalars(select(FiyatGoruntusu).where(
            FiyatGoruntusu.ilan_id.in_([i.id for i in grup])).order_by(FiyatGoruntusu.zaman, FiyatGoruntusu.id)))
    tarihler = [i.ilan_tarihi for i in grup if i.ilan_tarihi]
    return Gecmis(ilk_gorulme=min(i.ilk_gorulme for i in grup), ilan_tarihi=min(tarihler) if tarihler else None,
                  fiyatlar=fiyatlar, ilan_sayisi=len(grup))


def grup_anahtari(i: Ilan) -> tuple[str, int]:
    """Aynı araca ait ilanlar için ortak anahtar; araca bağlı olmayan ilan kendi başına bir araçtır."""
    return ("a", i.arac_id) if i.arac_id is not None else ("i", i.id)


def tekil(ilanlar: list[Ilan]) -> list[Ilan]:
    """Her araçtan tek ilan (en son görüleni) bırakır; araca bağlı olmayanlar olduğu gibi kalır."""
    secilen: dict[int, Ilan] = {}
    sonuc = []
    for i in ilanlar:
        if i.arac_id is None:
            sonuc.append(i)
        elif i.arac_id not in secilen or (i.son_gorulme, i.id) > (secilen[i.arac_id].son_gorulme, secilen[i.arac_id].id):
            secilen[i.arac_id] = i
    return sonuc + list(secilen.values())

