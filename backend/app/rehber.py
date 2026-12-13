"""Marka Rehberi: bir modelin ilanlarını kendi hasar sınıfındaki benzerleriyle karşılaştıran fırsat sıralaması.

Sabit bir indirim eşiği yoktur: uygun olan bütün ilanlar, sınıf ortalamasına (ortanca) göre ne kadar ucuz ya da
pahalı olduklarına göre sıralanır; en iyi fırsat en üstte.
"""
from datetime import datetime, timezone
from statistics import median
from typing import Literal

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import hasar, risk
from app.api.ilanlar import _ozet_alanlari
from app.arac import tekil
from app.config import ayarlar
from app.degerleme import GrupModeli
from app.models import Degerleme, Ilan
from app.piyasa import AZ_VERI, KALKTI

HasarSinifi = Literal["hasarsiz", "boyali", "degisenli", "ticari", "agir", "bilinmiyor"]
FiyatKategorisi = Literal["cok_uygun", "uygun", "piyasa", "pahali", "cok_pahali"]

SINIF_MIN_ORNEK = 3  # daha küçük sınıfın ortancası anlamsız; bu ilanlar listeye girmez
FIRSAT_SAYFA = 10
SINIF_ADLARI = {"hasarsiz": "hasarsız", "boyali": "boyalı", "degisenli": "değişenli",
               "ticari": "taksi/ticari/kiralık geçmişli", "bilinmiyor": "hasarı bilinmeyen"}


def hasar_sinifi(h: dict | None) -> HasarSinifi:
    if not h:
        return "bilinmiyor"
    if h.get("agir_hasar"):
        return "agir"
    durumlar = set((h.get("parcalar") or {}).values())
    if "degisen" in durumlar:
        return "degisenli"
    if durumlar & {"boyali", "lokal"}:
        return "boyali"
    if h.get("boyasiz") and h.get("degisensiz"):
        return "hasarsiz"
    return "bilinmiyor"


def fiyat_kategorisi(sapma: float) -> FiyatKategorisi:
    if sapma <= -10:
        return "cok_uygun"
    if sapma <= -3:
        return "uygun"
    if sapma < 3:
        return "piyasa"
    if sapma <= 10:
        return "pahali"
    return "cok_pahali"


def firsatlar(session: Session, marka_anahtar: str, model_anahtar: str, sayfa: int = 1, adet: int = FIRSAT_SAYFA,
              simdi: datetime | None = None) -> dict:
    simdi = simdi or datetime.now(timezone.utc)
    satirlar = session.execute(
        select(Ilan, Degerleme).outerjoin(Degerleme, Degerleme.ilan_id == Ilan.id)
        .where(Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar)
        .options(selectinload(Ilan.fiyatlar))
    ).all()
    ilanlar = [i for i, _ in satirlar]
    degerleme = {i.id: d for i, d in satirlar}
    egitim = [i for i in tekil(ilanlar) if i.yil is not None and i.km is not None and i.son_fiyat > 0]
    if len(egitim) < ayarlar.degerleme_min_ornek:
        return {"ilanlar": [], "toplam": 0, "detay_eksik": 0,
                "not": (f"Karşılaştırma için en az {ayarlar.degerleme_min_ornek} ilan gerekiyor "
                        f"(şu an {len(egitim)}).")}
    model = GrupModeli.uydur(egitim)

    # Detayı taranmamış ilanın hasar durumu bilinmez: sıralamaya ve sınıf ortancasına alınmaz, ayrıca sayılır.
    yayinda = [i for i in egitim if i.son_gorulme >= simdi - KALKTI]
    aktif = [i for i in yayinda if i.detay_zamani is not None]
    detay_eksik = sum(1 for i in yayinda if i.detay_zamani is None and not i.ilgilenmiyorum and not i.satildi)
    oran = {i.id: i.son_fiyat / float(np.exp(model.log_tahmin(i.yil, i.km, i.vites))) for i in aktif}
    sinif = {i.id: risk.sinif(i.risk, i.hasar) for i in aktif}
    sinif_oranlari: dict[str, list[float]] = {}
    yil_adet: dict[int, int] = {}
    for i in aktif:
        sinif_oranlari.setdefault(sinif[i.id], []).append(oran[i.id])
        yil_adet[i.yil] = yil_adet.get(i.yil, 0) + 1
    ortanca = {s: median(o) for s, o in sinif_oranlari.items()}
    gizli = hasar.gizli_idler(session, hasar.tercih_getir(session))

    uygun = []
    for i in aktif:
        s = sinif[i.id]
        n = len(sinif_oranlari[s])
        if s == "agir" or n < SINIF_MIN_ORNEK or i.ilgilenmiyorum or i.satildi or i.id in gizli:
            continue
        sapma = round((oran[i.id] / ortanca[s] - 1) * 100, 1)
        nedenler = []
        if n < AZ_VERI:
            nedenler.append(f"{SINIF_ADLARI[s]} sınıfında yalnız {n} ilan")
        if yil_adet[i.yil] < AZ_VERI:
            nedenler.append(f"{i.yil} yılında yalnız {yil_adet[i.yil]} ilan")
        uygun.append((sapma, i.son_fiyat, i.id, i, s, n, nedenler))
    uygun.sort(key=lambda u: u[:3])

    dilim = uygun[(sayfa - 1) * adet: sayfa * adet]
    return {
        "ilanlar": [
            {**_ozet_alanlari(i, simdi, degerleme[i.id]), "hasar_sinifi": s, "sinif_sapma_yuzde": sapma,
             "fiyat_kategorisi": fiyat_kategorisi(sapma), "sinif_orneklem": n, "az_veri": bool(nedenler),
             "az_veri_nedeni": "; ".join(nedenler) or None}
            for sapma, _, _, i, s, n, nedenler in dilim
        ],
        "toplam": len(uygun),
        "detay_eksik": detay_eksik,
        "not": None,
    }
