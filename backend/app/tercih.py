"""Kararlardan öğrenme: "ilgilenmiyorum" nedenlerinden açık kurallar, takip/red işaretlerinden kişisel puan.

Kurallar ancak aynı nedenle en az iki kez reddedilen değerlerden çıkar (tek bir red tesadüf olabilir).
"Satılmış" bir tercih değildir; kurallara ve puana girmez.
"""
from collections import Counter
from dataclasses import asdict, dataclass, field

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Degerleme, Ilan
from app.normalize import anahtar

NEDENLER = ["pahali", "km_yuksek", "hasarli", "renk", "konum", "satici", "satilmis", "diger"]
NEDEN_ADLARI = {"pahali": "pahalı", "km_yuksek": "km yüksek", "hasarli": "hasarlı", "renk": "renk",
                "konum": "konum", "satici": "satıcı tipi", "satilmis": "satılmış", "diger": "diğer"}
EN_AZ = 2
EN_AZ_ETIKET = 3
KOMSU = 5


@dataclass
class Kurallar:
    renkler: list[str] = field(default_factory=list)
    iller: list[str] = field(default_factory=list)
    satici_tipleri: list[str] = field(default_factory=list)
    km_ust: int | None = None
    sapma_ust: float | None = None
    hasarli: bool = False

    def sozluk(self) -> dict:
        return asdict(self)


def _tekrarlayan(ilanlar: list[Ilan], alan: str) -> list[str]:
    sayac = Counter(anahtar(getattr(i, alan)) for i in ilanlar if getattr(i, alan))
    gorunen: dict[str, str] = {}
    for i in ilanlar:
        if getattr(i, alan):
            gorunen.setdefault(anahtar(getattr(i, alan)), getattr(i, alan))
    return [gorunen[a] for a, n in sayac.items() if n >= EN_AZ]


def ogren(session: Session) -> Kurallar:
    reddedilen = session.scalars(select(Ilan).where(
        Ilan.ilgilenmiyorum.is_(True), Ilan.ilgilenmeme_nedeni.is_not(None)).order_by(Ilan.id)).all()
    neden = {n: [i for i in reddedilen if i.ilgilenmeme_nedeni == n] for n in NEDENLER}
    k = Kurallar(renkler=_tekrarlayan(neden["renk"], "renk"), iller=_tekrarlayan(neden["konum"], "il"),
                 satici_tipleri=_tekrarlayan(neden["satici"], "satici_tipi"),
                 hasarli=len(neden["hasarli"]) >= EN_AZ)
    kmler = [i.km for i in neden["km_yuksek"] if i.km is not None]
    if len(kmler) >= EN_AZ:
        k.km_ust = min(kmler)
    sapmalar = list(session.scalars(select(Degerleme.sapma_yuzde).where(
        Degerleme.ilan_id.in_([i.id for i in neden["pahali"]]))))
    if len(sapmalar) >= EN_AZ:
        k.sapma_ust = min(sapmalar)
    return k


def uymayanlar(ilan: Ilan, k: Kurallar, sapma: float | None, detay: dict | None) -> list[str]:
    """İlanın öğrenilen kurallardan hangilerine uymadığı (kullanıcıya gösterilecek adlarla)."""
    u = []
    if ilan.renk and anahtar(ilan.renk) in {anahtar(r) for r in k.renkler}:
        u.append("renk")
    if ilan.il and anahtar(ilan.il) in {anahtar(r) for r in k.iller}:
        u.append("konum")
    if ilan.satici_tipi and ilan.satici_tipi in k.satici_tipleri:
        u.append("satıcı tipi")
    if k.km_ust is not None and ilan.km is not None and ilan.km >= k.km_ust:
        u.append("km")
    if k.sapma_ust is not None and sapma is not None and sapma >= k.sapma_ust:
        u.append("fiyat")
    a = detay or {}
    if k.hasarli and (a.get("agir_hasar") or a.get("tramer_tutari") or a.get("hasar_kaydi")):
        u.append("hasar")
    return u


@dataclass
class PuanModeli:
    """Takip edilen (beğenilen) ve reddedilen ilanlara uzaklıkla ağırlıklı yakın komşu oyu."""

    noktalar: np.ndarray
    etiketler: np.ndarray
    kategoriler: list[tuple]
    ort: np.ndarray
    std: np.ndarray

    @staticmethod
    def _sayisal(i: Ilan, sapma: float | None) -> list[float]:
        return [float(i.yil or 0), float(np.log(max(i.km or 0, 1000))), float(np.log(max(i.son_fiyat, 1))),
                float(sapma or 0.0)]

    @staticmethod
    def _kategorik(i: Ilan) -> tuple:
        return (i.vites, i.yakit, anahtar(i.renk) or None, i.satici_tipi, anahtar(i.il) or None,
                f"{i.marka_anahtar}/{i.model_anahtar}")

    def puan(self, ilan: Ilan, sapma: float | None) -> int:
        x = (np.array(self._sayisal(ilan, sapma)) - self.ort) / self.std
        sayisal = np.sqrt(((self.noktalar - x) ** 2).sum(axis=1))
        kat = self._kategorik(ilan)
        ceza = np.array([sum(0.5 for a, b in zip(kat, k) if a and b and a != b) for k in self.kategoriler])
        uzaklik = sayisal + ceza
        en_yakin = np.argsort(uzaklik)[:KOMSU]
        w = 1.0 / (uzaklik[en_yakin] + 0.1)
        return int(round(100 * float((w * self.etiketler[en_yakin]).sum() / w.sum())))


def puan_modeli(session: Session) -> PuanModeli | None:
    """En az 3 takip edilen ve 3 reddedilen (satılmış hariç) ilan yoksa None."""
    begenilen = session.scalars(select(Ilan).where(Ilan.takip.is_(True))).all()
    reddedilen = session.scalars(select(Ilan).where(
        Ilan.ilgilenmiyorum.is_(True), Ilan.takip.is_(False),
        (Ilan.ilgilenmeme_nedeni.is_(None)) | (Ilan.ilgilenmeme_nedeni != "satilmis"))).all()
    if len(begenilen) < EN_AZ_ETIKET or len(reddedilen) < EN_AZ_ETIKET:
        return None
    ilanlar = [*begenilen, *reddedilen]
    sapmalar = dict(session.execute(select(Degerleme.ilan_id, Degerleme.sapma_yuzde).where(
        Degerleme.ilan_id.in_([i.id for i in ilanlar]))).all())
    ham = np.array([PuanModeli._sayisal(i, sapmalar.get(i.id)) for i in ilanlar])
    ort, std = ham.mean(axis=0), ham.std(axis=0)
    std[std < 1e-9] = 1.0
    return PuanModeli(noktalar=(ham - ort) / std,
                      etiketler=np.array([1.0] * len(begenilen) + [0.0] * len(reddedilen)),
                      kategoriler=[PuanModeli._kategorik(i) for i in ilanlar], ort=ort, std=std)
