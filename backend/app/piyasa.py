"""Piyasa panosu: model bazında haftalık medyan ilan fiyatı ve yayında kalma süresi.

Yarı elle toplamada her sayfa her gün okunmadığından "kalktı" bir tahmindir:
14 gündür görülmeyen ilan muhtemelen kalkmış sayılır.
"""
from datetime import date, datetime, time, timedelta, timezone
from statistics import median, quantiles

import numpy as np

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.arac import grup_anahtari, tekil
from app.config import ayarlar
from app.degerleme import GrupModeli
from app.models import Degerleme, Ilan

KALKTI = timedelta(days=14)
HAFTA_SAYISI = 26
EGILIM_HAFTA = 8
EGILIM_MIN = 6
HAFTA_MIN_ILAN = 5
AZ_VERI = 5  # bir yılda/sınıfta bundan az ilan varsa aralık ve karşılaştırma güvenilmez


def _pazartesi(g: date) -> date:
    return g - timedelta(days=g.weekday())


def _fiyat(ilan: Ilan, an: datetime) -> int:
    once = [f.fiyat for f in ilan.fiyatlar if f.zaman <= an]
    return once[-1] if once else (ilan.fiyatlar[0].fiyat if ilan.fiyatlar else ilan.son_fiyat)


def egilim(haftalik: list[dict]) -> dict:
    """Son 8 haftanın medyanlarına log-doğrusal eğim: aylık % değişim ve kısa yorum."""
    son = [h for h in haftalik[-EGILIM_HAFTA:] if h["adet"] >= HAFTA_MIN_ILAN]  # az ilanlı hafta yanıltır
    if len(son) < EGILIM_MIN:
        return {"durum": "yetersiz", "aylik_yuzde": None, "adet_degisim": None, "hafta_sayisi": len(son),
                "yorum": (f"Eğilim için en az {EGILIM_MIN} haftalık veri gerekiyor (şu an {len(son)} hafta; "
                          f"en az {HAFTA_MIN_ILAN} ilanı olan haftalar sayılır).")}
    x = np.array([(h["hafta"] - son[0]["hafta"]).days / 7 for h in son])
    # Endeks varsa (yıl/km/vitese göre düzeltilmiş fiyat) onu kullan: o hafta yayındaki araçların daha yeni
    # ya da daha az km'li olması fiyat artışı gibi görünmesin.
    duzeltilmis = all(h.get("endeks") for h in son)
    ad = "Yıl ve km farkı düzeltilmiş ilan fiyatları" if duzeltilmis else "Medyan ilan fiyatı"
    y = np.log(np.array([h["endeks"] if duzeltilmis else h["medyan"] for h in son], dtype=float))
    egim = float(np.polyfit(x, y, 1, w=np.sqrt([h["adet"] for h in son]))[0])
    aylik = round((np.exp(egim * 4.345) - 1) * 100, 1)
    adet = son[-1]["adet"] - son[0]["adet"]
    if abs(aylik) < 1:
        durum, yorum = "yatay", "Fiyatlar yatay; beklemenin belirgin bir avantajı görünmüyor."
        if duzeltilmis:
            yorum += " (Yıl ve km farkı düzeltildi.)"
    elif aylik < 0:
        durum, yorum = "dusuyor", (f"{ad} ayda yaklaşık %{str(abs(aylik)).replace(".", ",")} düşüyor; acele etmeyip "
                                    "beklemek avantajlı olabilir.")
    else:
        durum, yorum = "yukseliyor", (f"{ad} ayda yaklaşık %{str(aylik).replace(".", ",")} artıyor; beklemek "
                                       "pahalıya gelebilir.")
    if adet:
        yorum += f" Yayındaki ilan sayısı {abs(adet)} {'arttı' if adet > 0 else 'azaldı'}."
    return {"durum": durum, "aylik_yuzde": aylik, "adet_degisim": adet, "hafta_sayisi": len(son), "yorum": yorum}


def ozet(session: Session, marka_anahtar: str, model_anahtar: str, simdi: datetime | None = None) -> dict:
    simdi = simdi or datetime.now(timezone.utc)
    satirlar = session.execute(
        select(Ilan, Degerleme).outerjoin(Degerleme, Degerleme.ilan_id == Ilan.id)
        .where(Ilan.marka_anahtar == marka_anahtar, Ilan.model_anahtar == model_anahtar)
        .options(selectinload(Ilan.fiyatlar))
    ).all()
    ilanlar = [i for i, _ in satirlar]
    temsilciler = {i.id for i in tekil(ilanlar)}  # her araçtan en son görülen ilan
    aktif = [(i, d) for i, d in satirlar if i.id in temsilciler and i.son_gorulme >= simdi - KALKTI]
    kalkan = [i for i in ilanlar if i.id in temsilciler and i.son_gorulme < simdi - KALKTI]
    ilk_tarih: dict = {}
    for i in ilanlar:
        a = grup_anahtari(i)
        t = min(i.ilan_tarihi or i.ilk_gorulme.date(), i.ilk_gorulme.date())
        ilk_tarih[a] = min(ilk_tarih.get(a, t), t)

    egitim = [i for i in tekil(ilanlar) if i.yil is not None and i.km is not None and i.son_fiyat > 0]
    model = GrupModeli.uydur(egitim) if len(egitim) >= ayarlar.degerleme_min_ornek else None

    def oran(i: Ilan, fiyat: int) -> float | None:
        if model is None or i.yil is None or i.km is None:
            return None
        return fiyat / float(np.exp(model.log_tahmin(i.yil, i.km, i.vites)))

    haftalik = []
    bu_hafta = _pazartesi(simdi.date())
    for n in range(HAFTA_SAYISI - 1, -1, -1):
        bas_g = bu_hafta - timedelta(weeks=n)
        bas = datetime.combine(bas_g, time.min, tzinfo=timezone.utc)
        son = bas + timedelta(days=7) - timedelta(microseconds=1)
        hafta = {}  # aynı araç o hafta iki ilanla görünse de bir kez sayılır
        for i in sorted(ilanlar, key=lambda x: (x.son_gorulme, x.id)):
            if i.ilk_gorulme <= son and i.son_gorulme >= bas:
                hafta[grup_anahtari(i)] = (i, _fiyat(i, son))
        fiyatlar = [f for _, f in hafta.values()]
        if fiyatlar:
            oranlar = [o for i, f in hafta.values() if (o := oran(i, f)) is not None]
            haftalik.append({"hafta": bas_g, "medyan": int(median(fiyatlar)), "adet": len(fiyatlar),
                             "endeks": round(median(oranlar) * 100, 2) if oranlar else None})

    sureler = [(i.son_gorulme.date() - ilk_tarih[grup_anahtari(i)]).days for i in kalkan]
    return {
        "aktif_adet": len(aktif),
        "medyan_fiyat": int(median(i.son_fiyat for i, _ in aktif)) if aktif else None,
        "haftalik": haftalik,
        "egilim": egilim(haftalik),
        "kalkan_adet": len(kalkan),
        "ortalama_yayin_gun": round(sum(sureler) / len(sureler)) if sureler else None,
        "yillar": yil_bantlari([(i.yil, i.son_fiyat) for i, _ in aktif]),
        "dagilim": [{"ilan_id": i.id, "yil": i.yil, "km": i.km, "fiyat": i.son_fiyat,
                     "sapma_yuzde": d.sapma_yuzde if d else None} for i, d in aktif],
    }


def yil_bantlari(noktalar: list[tuple[int | None, int]]) -> list[dict]:
    """Yıla göre fiyat aralığı: en düşük, alt/üst çeyrek sınırı, ortanca, en yüksek. 4'ten az ilanda çeyrek yok."""
    yillar: dict[int, list[int]] = {}
    for yil, fiyat in noktalar:
        if yil is not None:
            yillar.setdefault(yil, []).append(fiyat)
    sonuc = []
    for yil in sorted(yillar):
        f = sorted(yillar[yil])
        q = quantiles(f, n=4, method="inclusive") if len(f) >= 4 else None
        sonuc.append({"yil": yil, "adet": len(f), "en_dusuk": f[0], "dusuk_ust": int(q[0]) if q else None,
                      "ortanca": int(median(f)), "yuksek_alt": int(q[2]) if q else None, "en_yuksek": f[-1],
                      "az_veri": len(f) < AZ_VERI})
    return sonuc


def markalar(session: Session) -> list[dict]:
    satirlar = session.execute(
        select(Ilan.marka_anahtar, func.min(Ilan.marka), func.count(func.distinct(Ilan.model_anahtar)), func.count())
        .where(Ilan.marka_anahtar.is_not(None), Ilan.model_anahtar.is_not(None))
        .group_by(Ilan.marka_anahtar)
        .order_by(func.count().desc(), Ilan.marka_anahtar)
    ).all()
    return [{"marka": m, "marka_anahtar": ma, "model_sayisi": ms, "adet": n} for ma, m, ms, n in satirlar]


def modeller(session: Session, marka_anahtar: str | None = None) -> list[dict]:
    kosul = [Ilan.marka_anahtar.is_not(None), Ilan.model_anahtar.is_not(None)]
    if marka_anahtar is not None:
        kosul.append(Ilan.marka_anahtar == marka_anahtar)
    satirlar = session.execute(
        select(Ilan.marka_anahtar, Ilan.model_anahtar, func.min(Ilan.marka), func.min(Ilan.model), func.count())
        .where(*kosul)
        .group_by(Ilan.marka_anahtar, Ilan.model_anahtar)
        .order_by(func.count().desc(), Ilan.marka_anahtar, Ilan.model_anahtar)
    ).all()
    return [{"marka": m, "model": mo, "marka_anahtar": ma, "model_anahtar": moa, "adet": n}
            for ma, moa, m, mo, n in satirlar]
