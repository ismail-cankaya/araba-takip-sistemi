"""Adil piyasa değeri: aynı marka+model ilanlarından log-doğrusal regresyon.

log(fiyat) ~ 1 + yıl + log(km) (+ otomatik vites). Aykırı ilanlar (kapora, hatalı fiyat)
MAD ile atılıp model yeniden uydurulur; aralık, kalan artıkların %10–%90 dilimleridir.
Adil değer ilan fiyatlarına göredir, gerçek satış fiyatı değildir.
"""
from datetime import datetime, timedelta, timezone

import numpy as np
from sqlalchemy import delete, select, tuple_
from sqlalchemy.orm import Session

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
    return len(session.scalars(_aday_sorgusu(simdi).where(
        Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar)).all())


def _matris(ilanlar: list[Ilan]) -> np.ndarray:
    yil = np.array([i.yil for i in ilanlar], dtype=float)
    km = np.log(np.array([max(i.km, 1000) for i in ilanlar], dtype=float))
    sutunlar = [np.ones(len(ilanlar))]
    for s in (yil - yil.mean(), km - km.mean()):
        if s.std() > 1e-9:  # hepsi aynıysa sütun tekil olur; atla
            sutunlar.append(s)
    otomatik = np.array([1.0 if i.vites in ("otomatik", "yari_otomatik") else 0.0 for i in ilanlar])
    if 5 <= otomatik.sum() <= len(ilanlar) - 5:
        sutunlar.append(otomatik)
    return np.column_stack(sutunlar)


def _uydur(X: np.ndarray, y: np.ndarray, maske: np.ndarray) -> np.ndarray:
    beta, *_ = np.linalg.lstsq(X[maske], y[maske], rcond=None)
    return beta


def _grup_degerle(ilanlar: list[Ilan], simdi: datetime) -> list[Degerleme]:
    X = _matris(ilanlar)
    y = np.log(np.array([i.son_fiyat for i in ilanlar], dtype=float))
    maske = np.ones(len(ilanlar), dtype=bool)
    beta = _uydur(X, y, maske)
    artik = y - X @ beta
    mad = np.median(np.abs(artik - np.median(artik))) * 1.4826
    if mad > 1e-9:
        maske = np.abs(artik - np.median(artik)) / mad <= AYKIRI_ESIK
        if maske.sum() >= X.shape[1] + 2:
            beta = _uydur(X, y, maske)
    tahmin = X @ beta
    kalan = (y - tahmin)[maske]
    q_alt, q_ust = np.quantile(kalan, [0.10, 0.90]) if len(kalan) else (0.0, 0.0)
    sonuc = []
    for i, t in zip(ilanlar, tahmin):
        adil = float(np.exp(t))
        sonuc.append(Degerleme(
            ilan_id=i.id, adil_deger=round(adil, -3), alt=round(adil * np.exp(min(q_alt, 0)), -3),
            ust=round(adil * np.exp(max(q_ust, 0)), -3),
            sapma_yuzde=round((i.son_fiyat - adil) / adil * 100, 1),
            orneklem=int(maske.sum()), zaman=simdi,
        ))
    return sonuc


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
        if len(ilanlar) < ayarlar.degerleme_min_ornek:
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
