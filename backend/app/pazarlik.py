"""Pazarlık asistanı: kural tabanlı teklif aralığı ve gerekçeleri."""
from datetime import datetime

from app.arac import Gecmis
from app.degerleme import piyasa_metni
from app.models import Degerleme, Ilan

TABAN = 3.0
TAVAN = 20.0


def _bin(n: float) -> int:
    return int(round(n, -3))


def yayin_gunu(ilan: Ilan, simdi: datetime, gecmis: Gecmis | None = None) -> int:
    kaynak = gecmis or ilan
    bas = kaynak.ilk_gorulme.date()
    if kaynak.ilan_tarihi and kaynak.ilan_tarihi < bas:
        bas = kaynak.ilan_tarihi
    return (simdi.date() - bas).days


def oneri(ilan: Ilan, d: Degerleme | None, detay: dict | None, simdi: datetime,
          gecmis: Gecmis | None = None) -> dict:
    """`gecmis` verilirse yayın süresi ve fiyat düşüşleri aracın tüm ilanlarından hesaplanır."""
    a = detay or {}
    indirim = TABAN
    g = [f"İlan fiyatı ile satış fiyatı arasında genelde pay vardır (taban %{TABAN:g})."]
    gun = yayin_gunu(ilan, simdi, gecmis)
    if gun >= 30:
        indirim += 2
        g.append(f"İlan en az {gun} gündür yayında; satıcı sabırsızlanmış olabilir (+%2).")
    if gun >= 60:
        indirim += 2
        g.append("60 günü geçmiş ilan: ek pazarlık payı (+%2).")
    if a.get("acil"):
        indirim += 2
        g.append("Açıklamada acil satış ifadesi var (+%2).")
    if a.get("pazarlik"):
        indirim += 1
        g.append("Satıcı pazarlık payı olduğunu yazmış (+%1).")
    if a.get("tramer_tutari") or a.get("hasar_kaydi") or a.get("agir_hasar"):
        indirim += 3
        g.append("Hasar/tramer kaydı fiyatı düşürür (+%3).")
    fiyatlar = gecmis.fiyat_listesi() if gecmis else [f.fiyat for f in ilan.fiyatlar]
    dusus = sum(1 for x, y in zip(fiyatlar, fiyatlar[1:]) if y < x)
    if dusus:
        ek = min(dusus, 3)
        indirim += ek
        g.append(f"Fiyat {dusus} kez düşürülmüş; satıcı esnek (+%{ek}).")
    if d is None:
        g.append("Piyasa değeri yok (bu model için yeterli ilan birikmedi); öneri yalnızca kurallara dayanıyor.")
    else:
        g.append(f"Fiyat {piyasa_metni(d.sapma_yuzde)} (tahmini adil değer {_bin(d.adil_deger):,} TL)."
                 .replace(",", "."))
        if d.sapma_yuzde >= 3:
            indirim += d.sapma_yuzde
            g.append(f"Piyasa üstündeki fark kadar indirim istenebilir (+%{d.sapma_yuzde:g}).")
    indirim = round(min(indirim, TAVAN), 1)
    if indirim == TAVAN:
        g.append(f"Toplam indirim %{TAVAN:g} ile sınırlandı.")
    p = ilan.son_fiyat
    return {
        "indirim_yuzde": indirim,
        "acilis": _bin(p * (1 - (indirim + 4) / 100)),
        "hedef": _bin(p * (1 - indirim / 100)),
        "vazgecme": _bin(p * (1 - indirim / 200)),
        "gerekceler": g,
    }
