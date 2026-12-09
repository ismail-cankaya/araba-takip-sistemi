"""Satıcı modu: kullanıcının kendi aracı için piyasa değeri ve tahmini satış süresi.

"Kalktı" (14 gündür görülmedi) satıldı demek değildir; süre tahmini kabadır.
"""
from datetime import datetime
from statistics import median

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.arac import gecmis, tekil
from app.config import ayarlar
from app.degerleme import GrupModeli, grup_ilanlari
from app.models import Ilan
from app.piyasa import KALKTI

KOMSU = 10
MIN_KALKAN = 5


def kalkan_araclar(session: Session, marka_anahtar: str, model_anahtar: str, simdi: datetime) -> list[tuple[Ilan, int]]:
    """14 gündür hiçbir ilanı görülmeyen araçlar: (en son görülen ilanı, ilk ilandan son görülmeye gün)."""
    ilanlar = session.scalars(select(Ilan).where(
        Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar,
        Ilan.yil.is_not(None), Ilan.km.is_not(None)).order_by(Ilan.id)).all()
    sonuc = []
    for i in tekil(list(ilanlar)):
        if i.son_gorulme >= simdi - KALKTI and not i.satildi:  # "satılmış" işareti kalkmayı beklemez
            continue
        g = gecmis(session, i)
        bas = g.ilk_gorulme.date()
        if g.ilan_tarihi and g.ilan_tarihi < bas:
            bas = g.ilan_tarihi
        sonuc.append((i, (i.son_gorulme.date() - bas).days))
    return sonuc


def degerle(session: Session, marka_anahtar: str, model_anahtar: str, yil: int, km: int,
            vites: str | None, fiyat: int | None, simdi: datetime) -> dict:
    ilanlar = tekil(grup_ilanlari(session, marka_anahtar, model_anahtar, simdi))
    if len(ilanlar) < ayarlar.degerleme_min_ornek:
        return {"yeterli": False, "orneklem": len(ilanlar), "gereken": ayarlar.degerleme_min_ornek}
    m = GrupModeli.uydur(ilanlar)
    adil, alt, ust = m.tahmin(yil, km, vites)
    ham = float(np.exp(m.log_tahmin(yil, km, vites)))
    hedef = fiyat or adil
    sapma = round((hedef - ham) / ham * 100, 1)

    noktalar = []
    for i, gun in kalkan_araclar(session, marka_anahtar, model_anahtar, simdi):
        t = float(np.exp(m.log_tahmin(i.yil, i.km, i.vites)))
        noktalar.append(((i.son_fiyat - t) / t * 100, gun))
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
