"""Adil piyasa değeri: aynı marka+model ilanlarından log-doğrusal regresyon.

log(fiyat) ~ 1 + yıl + log(km) (+ otomatik vites). Aykırı ilanlar (kapora, hatalı fiyat)
MAD ile atılıp model yeniden uydurulur; aralık, kalan artıkların %10–%90 dilimleridir.
Adil değer ilan fiyatlarına göredir, gerçek satış fiyatı değildir.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import numpy as np
from sqlalchemy import delete, select, tuple_
from sqlalchemy.orm import Session

from app.arac import tekil
from app.config import ayarlar
from app.models import Degerleme, Ilan

PENCERE = timedelta(days=60)
AYKIRI_ESIK = 3.5  # robust z
COK_UCUZ = -20.0


def _aday_sorgusu(simdi: datetime):
    return select(Ilan).where(
        Ilan.son_gorulme >= simdi - PENCERE,
        Ilan.yil.is_not(None), Ilan.km.is_not(None), Ilan.son_fiyat > 0,
        Ilan.marka_anahtar.is_not(None), Ilan.model_anahtar.is_not(None),
    )


def grup_ornek_sayisi(session: Session, marka_anahtar: str, model_anahtar: str, simdi: datetime | None = None) -> int:
    simdi = simdi or datetime.now(timezone.utc)
    return len(tekil(session.scalars(_aday_sorgusu(simdi).where(
        Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar)).all()))


def _otomatik(vites: str | None) -> float:
    return 1.0 if vites in ("otomatik", "yari_otomatik") else 0.0


@dataclass
class GrupModeli:
    """Bir marka+model grubu için uydurulmuş log-doğrusal fiyat modeli."""

    yil_ort: float
    km_ort: float
    yil_var: bool
    km_var: bool
    vites_var: bool
    beta: np.ndarray
    q_alt: float
    q_ust: float
    orneklem: int

    def _satir(self, yil: float, km: float, vites: str | None) -> list[float]:
        r = [1.0]
        if self.yil_var:
            r.append(yil - self.yil_ort)
        if self.km_var:
            r.append(np.log(max(km, 1000)) - self.km_ort)
        if self.vites_var:
            r.append(_otomatik(vites))
        return r

    def log_tahmin(self, yil: float, km: float, vites: str | None) -> float:
        return float(np.array(self._satir(yil, km, vites)) @ self.beta)

    def tahmin(self, yil: float, km: float, vites: str | None) -> tuple[int, int, int]:
        adil = float(np.exp(self.log_tahmin(yil, km, vites)))
        return (int(round(adil, -3)), int(round(adil * np.exp(min(self.q_alt, 0)), -3)),
                int(round(adil * np.exp(max(self.q_ust, 0)), -3)))

    @classmethod
    def uydur(cls, ilanlar: list[Ilan]) -> "GrupModeli":
        ilanlar = tekil(ilanlar)  # aynı aracın iki ilanı modeli iki kez etkilemesin
        yil = np.array([i.yil for i in ilanlar], dtype=float)
        km = np.log(np.array([max(i.km, 1000) for i in ilanlar], dtype=float))
        otomatik = np.array([_otomatik(i.vites) for i in ilanlar])
        m = cls(yil_ort=float(yil.mean()), km_ort=float(km.mean()),
                yil_var=bool(yil.std() > 1e-9), km_var=bool(km.std() > 1e-9),  # hepsi aynıysa sütun tekil olur
                vites_var=bool(5 <= otomatik.sum() <= len(ilanlar) - 5),
                beta=np.zeros(0), q_alt=0.0, q_ust=0.0, orneklem=len(ilanlar))
        X = np.array([m._satir(i.yil, i.km, i.vites) for i in ilanlar])
        y = np.log(np.array([i.son_fiyat for i in ilanlar], dtype=float))
        maske = np.ones(len(ilanlar), dtype=bool)
        beta = _uydur(X, y, maske)
        artik = y - X @ beta
        mad = np.median(np.abs(artik - np.median(artik))) * 1.4826
        if mad > 1e-9:
            maske = np.abs(artik - np.median(artik)) / mad <= AYKIRI_ESIK
            if maske.sum() >= X.shape[1] + 2:
                beta = _uydur(X, y, maske)
            else:
                maske = np.ones(len(ilanlar), dtype=bool)
        kalan = (y - X @ beta)[maske]
        q_alt, q_ust = np.quantile(kalan, [0.10, 0.90]) if len(kalan) else (0.0, 0.0)
        m.beta, m.q_alt, m.q_ust, m.orneklem = beta, float(q_alt), float(q_ust), int(maske.sum())
        return m


def _uydur(X: np.ndarray, y: np.ndarray, maske: np.ndarray) -> np.ndarray:
    beta, *_ = np.linalg.lstsq(X[maske], y[maske], rcond=None)
    return beta


def _grup_degerle(ilanlar: list[Ilan], simdi: datetime) -> list[Degerleme]:
    m = GrupModeli.uydur(ilanlar)
    sonuc = []
    for i in ilanlar:
        adil, alt, ust = m.tahmin(i.yil, i.km, i.vites)
        ham = float(np.exp(m.log_tahmin(i.yil, i.km, i.vites)))
        sonuc.append(Degerleme(
            ilan_id=i.id, adil_deger=adil, alt=alt, ust=ust,
            sapma_yuzde=round((i.son_fiyat - ham) / ham * 100, 1), orneklem=m.orneklem, zaman=simdi,
        ))
    return sonuc


def grup_ilanlari(session: Session, marka_anahtar: str, model_anahtar: str, simdi: datetime) -> list[Ilan]:
    return list(session.scalars(_aday_sorgusu(simdi).where(
        Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar)))


def degerle(session: Session, gruplar: set[tuple[str, str]] | None = None, simdi: datetime | None = None) -> int:
    """Verilen (marka_anahtar, model_anahtar) gruplarını (None: hepsi) yeniden değerler."""
    simdi = simdi or datetime.now(timezone.utc)
    sorgu = _aday_sorgusu(simdi)
    if gruplar is not None:
        if not gruplar:
            return 0
        sorgu = sorgu.where(tuple_(Ilan.marka_anahtar, Ilan.model_anahtar).in_(list(gruplar)))
    adaylar: dict[tuple[str, str], list[Ilan]] = {}
    for i in session.scalars(sorgu):
        adaylar.setdefault((i.marka_anahtar, i.model_anahtar), []).append(i)

    # Hedef gruplardaki eski değerlemeleri sil (grubu artık yetersiz olanlar dahil).
    silme = delete(Degerleme)
    if gruplar is not None:
        silme = silme.where(Degerleme.ilan_id.in_(select(Ilan.id).where(
            tuple_(Ilan.marka_anahtar, Ilan.model_anahtar).in_(list(gruplar)))))
    session.execute(silme)

    yazilan = 0
    for ilanlar in adaylar.values():
        if len(tekil(ilanlar)) < ayarlar.degerleme_min_ornek:
            continue
        session.add_all(_grup_degerle(ilanlar, simdi))
        yazilan += len(ilanlar)
    session.flush()
    return yazilan


def uyari(d: Degerleme | None) -> str | None:
    if d is None or d.sapma_yuzde > COK_UCUZ:
        return None
    return ("Piyasanın çok altında: ağır hasar, değişen parça, yüksek tramer, km düşürme ya da "
            "kapora ilanı olabilir. Açıklamayı ve tramer kaydını kontrol edin.")


def piyasa_metni(sapma: float | None) -> str | None:
    if sapma is None or abs(sapma) < 3:
        return "piyasa fiyatında" if sapma is not None else None
    yon = "altında" if sapma < 0 else "üstünde"
    return f"piyasanın %{abs(sapma):.0f} {yon}"
