"""Toplam sahip olma maliyeti: yıllık MTV, yakıt, sigorta, kasko, bakım, muayene."""

import copy
import re
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Ilan, MaliyetAyari

HACIM_SINIRLARI = [1300, 1600, 1800, 2000, 2500, 3000, 3500, 4000]  # son satır: 4001 ve yukarısı
YAS_GRUPLARI = [3, 6, 11, 15]  # 1-3, 4-6, 7-11, 12-15, 16+

# 2026 MTV, Seri No: 58 MTV Genel Tebliği. "2018_sonrasi": (I) sayılı tarife en düşük değer dilimi;
# "2017_oncesi": (I/A) sayılı tarife. Satırlar hacim, sütunlar yaş grubu.
MTV_2026 = {
    "yil": 2026,
    "2018_sonrasi": [
        [5750, 4010, 2238, 1689, 593],
        [10016, 7510, 4354, 3077, 1181],
        [19472, 15226, 8948, 5458, 2113],
        [30679, 23625, 13886, 8264, 3248],
        [46027, 33413, 20874, 12465, 4930],
        [64175, 55837, 34878, 18758, 6875],
        [97744, 87954, 52976, 26443, 9684],
        [153684, 132712, 78152, 34878, 13886],
        [251554, 188627, 111714, 50206, 19472],
    ],
    "2017_oncesi": [
        [5750, 4010, 2238, 1689, 593],
        [10016, 7510, 4354, 3077, 1181],
        [17705, 13829, 8145, 4957, 1917],
        [27898, 21478, 12624, 7510, 2958],
        [41840, 30372, 18977, 11333, 4479],
        [58347, 50754, 31704, 17044, 6255],
        [88859, 79955, 48158, 24031, 8813],
        [139721, 120647, 71048, 31704, 12624],
        [228681, 171485, 101555, 45632, 17705],
    ],
}

VARSAYILAN = {
    "yillik_km": 15000,
    "yakit_fiyatlari": {"benzin": 72.7, "dizel": 91.5, "lpg": 46.5},  # TL/L, İstanbul, 6 Aralık 2026
    "tuketim": {"benzin": 7.0, "dizel": 5.5, "lpg": 9.0, "hibrit": 4.5},  # L/100 km
    "lpg_benzin_orani": 0.10,
    "trafik_sigortasi": 12000,
    "kasko_orani": 0.025,
    "bakim": 15000,
    "yuksek_km_esigi": 150000,
    "yuksek_km_ek_bakim": 10000,
    "lpg_bakim": 3000,
    "muayene": 1500,
    "deger_kaybi_orani": 0.0,
    "mtv": MTV_2026,
}

_HACIM = re.compile(r"(?<![\d.])([0-6][.,]\d)(?![\d.])")


def motor_hacmi(ilan: Ilan) -> int | None:
    """İlan adından motor hacmi (cm³): "Clio 1.2 Joy" -> 1200."""
    metin = " ".join(p for p in (ilan.model_adi, ilan.seri) if p)
    m = _HACIM.search(metin)
    if not m:
        return None
    litre = float(m.group(1).replace(",", "."))
    return round(litre * 1000) if litre >= 0.6 else None


def mtv(cc: int | None, model_yili: int | None, yil: int, tablolar: dict) -> int | None:
    if not cc or not model_yili:
        return None
    satir = next((i for i, s in enumerate(HACIM_SINIRLARI) if cc <= s), len(HACIM_SINIRLARI))
    yas = max(1, yil - model_yili + 1)
    sutun = next((i for i, s in enumerate(YAS_GRUPLARI) if yas <= s), len(YAS_GRUPLARI))
    tablo = tablolar["2018_sonrasi"] if model_yili >= 2018 else tablolar["2017_oncesi"]
    return tablo[satir][sutun]


def _o(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def _yakit(ilan: Ilan, a: dict, km: int) -> tuple[int | None, str]:
    f, t = a["yakit_fiyatlari"], a["tuketim"]
    y = ilan.yakit
    if y == "benzin_lpg":
        b = a["lpg_benzin_orani"]
        tutar = km * (1 - b) / 100 * t["lpg"] * f["lpg"] + km * b / 100 * t["benzin"] * f["benzin"]
        return round(tutar), f"LPG {_o(t['lpg'])} L/100 km, yolun %{round(b * 100)}'u benzinle"
    if y in ("benzin", "dizel"):
        return round(km / 100 * t[y] * f[y]), f"{_o(t[y])} L/100 km × {_o(f[y])} TL"
    if y == "hibrit":
        return round(km / 100 * t["hibrit"] * f["benzin"]), f"{_o(t['hibrit'])} L/100 km benzin"
    return None, "yakıt türü için hesap yok"


def hesapla(ilan: Ilan, ayarlar: dict, simdi: datetime, yillik_km: int | None = None) -> dict:
    a = ayarlar
    km = yillik_km or a["yillik_km"]
    fiyat = ilan.son_fiyat
    cc = motor_hacmi(ilan)
    yakit, yakit_not = _yakit(ilan, a, km)
    bakim = a["bakim"]
    bakim_not = ["periyodik"]
    if ilan.km and ilan.km > a["yuksek_km_esigi"]:
        bakim += a["yuksek_km_ek_bakim"]
        bakim_not.append(f"{a['yuksek_km_esigi']:,} km üstü ek".replace(",", "."))
    if ilan.yakit == "benzin_lpg":
        bakim += a["lpg_bakim"]
        bakim_not.append("LPG bakımı")
    mtv_tutar = mtv(cc, ilan.yil, simdi.year, a["mtv"])
    kalemler = [
        {"anahtar": "mtv", "ad": "MTV", "tutar": mtv_tutar,
         "aciklama": f"{cc} cm³, {simdi.year} tarifesi" if mtv_tutar is not None
         else "motor hacmi ilan adından anlaşılamadı"},
        {"anahtar": "yakit", "ad": "Yakıt", "tutar": yakit, "aciklama": yakit_not},
        {"anahtar": "trafik", "ad": "Trafik sigortası", "tutar": a["trafik_sigortasi"], "aciklama": "tahmini"},
        {"anahtar": "kasko", "ad": "Kasko", "tutar": round(fiyat * a["kasko_orani"]),
         "aciklama": f"araç değerinin %{_o(a['kasko_orani'] * 100)}'i, tahmini"},
        {"anahtar": "bakim", "ad": "Bakım", "tutar": bakim, "aciklama": " + ".join(bakim_not)},
        {"anahtar": "muayene", "ad": "Muayene", "tutar": a["muayene"], "aciklama": "2 yılda bir, yıllığa bölünmüş"},
    ]
    if a.get("deger_kaybi_orani"):
        kalemler.append({"anahtar": "deger_kaybi", "ad": "Değer kaybı",
                         "tutar": round(fiyat * a["deger_kaybi_orani"]), "aciklama": "ayarlardan"})
    toplam = sum(k["tutar"] or 0 for k in kalemler)
    return {
        "yillik_km": km,
        "kalemler": kalemler,
        "yillik_toplam": toplam,
        "aylik": round(toplam / 12),
        "km_basi": round(toplam / km, 2),
        "eksik": [k["ad"] for k in kalemler if k["tutar"] is None],
    }


def _birlestir(taban: dict, ek: dict) -> dict:
    sonuc = copy.deepcopy(taban)
    for k, v in ek.items():
        if isinstance(v, dict) and isinstance(sonuc.get(k), dict) and k != "mtv":
            sonuc[k] = _birlestir(sonuc[k], v)
        else:
            sonuc[k] = v
    return sonuc


def ayarlari_getir(session: Session) -> dict:
    kayit = session.get(MaliyetAyari, 1)
    return _birlestir(VARSAYILAN, kayit.degerler if kayit else {})


def ayarlari_guncelle(session: Session, degisiklik: dict) -> dict:
    kayit = session.get(MaliyetAyari, 1)
    yeni = _birlestir(kayit.degerler if kayit else {}, degisiklik)
    if kayit:
        kayit.degerler = yeni
        kayit.zaman = datetime.now(UTC)
    else:
        session.add(MaliyetAyari(id=1, degerler=yeni, zaman=datetime.now(UTC)))
    session.flush()
    return ayarlari_getir(session)
