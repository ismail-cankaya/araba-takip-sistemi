"""Satıcı modu: kullanıcının kendi aracı için piyasa değeri ve tahmini satış süresi.

"Kalktı" (14 gündür görülmedi) satıldı demek değildir; süre tahmini kabadır.
"""
from datetime import datetime
from statistics import median

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import ayarlar
from app.degerleme import GrupModeli, grup_ilanlari
from app.models import Ilan
from app.piyasa import KALKTI

KOMSU = 10
MIN_KALKAN = 5


def _gun(i: Ilan) -> int:
    bas = i.ilk_gorulme.date()
    if i.ilan_tarihi and i.ilan_tarihi < bas:
        bas = i.ilan_tarihi
    return (i.son_gorulme.date() - bas).days


def degerle(session: Session, marka_anahtar: str, model_anahtar: str, yil: int, km: int,
            vites: str | None, fiyat: int | None, simdi: datetime) -> dict:
    ilanlar = grup_ilanlari(session, marka_anahtar, model_anahtar, simdi)
    if len(ilanlar) < ayarlar.degerleme_min_ornek:
        return {"yeterli": False, "orneklem": len(ilanlar), "gereken": ayarlar.degerleme_min_ornek}
    m = GrupModeli.uydur(ilanlar)
    adil, alt, ust = m.tahmin(yil, km, vites)
    ham = float(np.exp(m.log_tahmin(yil, km, vites)))
    hedef = fiyat or adil
    sapma = round((hedef - ham) / ham * 100, 1)

    kalkan = session.scalars(select(Ilan).where(
        Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar,
        Ilan.son_gorulme < simdi - KALKTI, Ilan.yil.is_not(None), Ilan.km.is_not(None))).all()
    noktalar = []
    for i in kalkan:
        t = float(np.exp(m.log_tahmin(i.yil, i.km, i.vites)))
        noktalar.append(((i.son_fiyat - t) / t * 100, _gun(i)))
    tahmini_gun, gun_orneklem = None, 0
    if len(noktalar) >= MIN_KALKAN:
        yakin = sorted(noktalar, key=lambda n: abs(n[0] - sapma))[:KOMSU]
        tahmini_gun, gun_orneklem = round(median(g for _, g in yakin)), len(yakin)

    aktif = [i for i in ilanlar if i.son_gorulme >= simdi - KALKTI]
    benzer = [i for i in aktif if abs(i.yil - yil) <= 1 and abs(i.km - km) <= 30000]
    return {
        "yeterli": True, "orneklem": m.orneklem, "adil_deger": adil, "alt": alt, "ust": ust,
        "fiyat": fiyat, "sapma_yuzde": sapma, "tahmini_gun": tahmini_gun, "gun_orneklem": gun_orneklem,
        "benzer_aktif": len(benzer), "daha_ucuz_benzer": sum(1 for i in benzer if i.son_fiyat < hedef),
    }
