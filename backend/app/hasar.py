"""Boya / değişen / tramer: site bölümlerini ayrıştırma, açıklamayla birleştirme, tercih ihlalleri.

Parçalar 13 standart ekspertiz parçasına eşlenir. Açıklama esastır: sitede gösterilen her zaman doğru
olmayabilir; açıklama bir konuda bilgi veriyorsa o konuda siteyi ezer ve fark `cakismalar`a yazılır.
"""
import json
import logging
import re

from selectolax.lexbor import LexborHTMLParser as HTMLParser

log = logging.getLogger(__name__)

PARCALAR = ["on_tampon", "kaput", "tavan", "bagaj", "arka_tampon", "sol_on_camurluk", "sol_on_kapi",
            "sol_arka_kapi", "sol_arka_camurluk", "sag_on_camurluk", "sag_on_kapi", "sag_arka_kapi",
            "sag_arka_camurluk"]
PARCA_ADLARI = {
    "on_tampon": "Ön tampon", "kaput": "Kaput", "tavan": "Tavan", "bagaj": "Bagaj", "arka_tampon": "Arka tampon",
    "sol_on_camurluk": "Sol ön çamurluk", "sol_on_kapi": "Sol ön kapı", "sol_arka_kapi": "Sol arka kapı",
    "sol_arka_camurluk": "Sol arka çamurluk", "sag_on_camurluk": "Sağ ön çamurluk", "sag_on_kapi": "Sağ ön kapı",
    "sag_arka_kapi": "Sağ arka kapı", "sag_arka_camurluk": "Sağ arka çamurluk",
}
DURUM_ADLARI = {"orijinal": "orijinal", "lokal": "lokal boyalı", "boyali": "boyalı", "degisen": "değişen"}

_SAHIBINDEN_PARCA = {
    "front-bumper": "on_tampon", "front-hood": "kaput", "roof": "tavan", "rear-hood": "bagaj",
    "rear-bumper": "arka_tampon", "front-left-mudguard": "sol_on_camurluk", "front-left-door": "sol_on_kapi",
    "rear-left-door": "sol_arka_kapi", "rear-left-mudguard": "sol_arka_camurluk",
    "front-right-mudguard": "sag_on_camurluk", "front-right-door": "sag_on_kapi",
    "rear-right-door": "sag_arka_kapi", "rear-right-mudguard": "sag_arka_camurluk",
}
_SAHIBINDEN_DURUM = [("local-painted", "lokal"), ("painted", "boyali"), ("changed", "degisen"),
                     ("original", "orijinal")]
_ARABAM_DAMAGE = re.compile(r"window\.damage\s*=\s*(\[.*?\])\s*;", re.S)


def _kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


def parca_anahtari(ad: str) -> str | None:
    """Serbest parça adını standart anahtara eşler; yön eksik ya da tanınmıyorsa None."""
    t = _kucuk(ad or "").strip()
    if re.search(r"arka kaput|bagaj", t):
        return "bagaj"
    if "kaput" in t:
        return "kaput"
    if "tavan" in t:
        return "tavan"
    on, arka = bool(re.search(r"\bön\b", t)), bool(re.search(r"\barka\b", t))
    if "tampon" in t:
        return "on_tampon" if on and not arka else "arka_tampon" if arka and not on else None
    yan = "sag" if re.search(r"\bsağ\b", t) else "sol" if re.search(r"\bsol\b", t) else None
    konum = "on" if on and not arka else "arka" if arka and not on else None
    if re.search(r"\bkapı\b", t):
        tur = "kapi"
    elif re.search(r"\bçam", t):
        tur = "camurluk"
    else:
        return None
    return f"{yan}_{konum}_{tur}" if yan and konum else None


def _sonuc(parcalar: dict, diger=None, tramer=None, agir_hasar=None) -> dict:
    return {"parcalar": parcalar, "diger": diger or [], "tramer": tramer, "agir_hasar": agir_hasar}


def _tutar(metin: str) -> int | None:
    m = re.search(r"(\d{1,3}(?:[.\s]\d{3})+|\d+)", metin)
    return int(re.sub(r"[.\s]", "", m.group(1))) if m else None


def arabam_hasar(html: str) -> dict | None:
    agac = HTMLParser(html or "")
    bolum = agac.css_first("#tab-damage-information")
    if bolum is None:
        return None
    m = _ARABAM_DAMAGE.search(bolum.html or "")
    if not m:
        log.warning("arabam.com hasar bölümünde window.damage yok")
        return None
    try:
        veri = json.loads(m.group(1))
    except ValueError:
        log.warning("arabam.com hasar verisi çözülemedi")
        return None
    parcalar: dict[str, str] = {}
    for p in veri if isinstance(veri, list) else []:
        if not isinstance(p, dict):
            continue
        anahtar, deger = parca_anahtari(str(p.get("Name") or "")), str(p.get("ValueText") or "").lower()
        durum = ("lokal" if "local" in deger else "boyali" if "paint" in deger else
                 "degisen" if "chang" in deger else "orijinal" if re.search(r"orginal|original", deger) else None)
        if anahtar and durum:
            parcalar[anahtar] = durum
    tramer_el = bolum.css_first(".tramer-info")
    tramer = _tutar(tramer_el.text()) if tramer_el is not None else None
    if not parcalar and tramer is None:
        return None
    return _sonuc(parcalar, tramer=tramer)


def sahibinden_hasar(html: str) -> dict | None:
    agac = HTMLParser(html or "")
    parcalar: dict[str, str] = {}
    for el in agac.css(".damage-area .car-parts > div"):
        siniflar = (el.attributes.get("class") or "").split()
        anahtar = next((_SAHIBINDEN_PARCA[s] for s in siniflar if s in _SAHIBINDEN_PARCA), None)
        durum = next((d for on_ek, d in _SAHIBINDEN_DURUM for s in siniflar if s.startswith(on_ek)), None)
        if anahtar and durum:
            parcalar[anahtar] = durum
    if not parcalar:
        return None
    diger, digerde = [], False
    for li in agac.css(".damage-area .car-damage-info-list li"):
        sinif = li.attributes.get("class") or ""
        if "pair-title" in sinif:
            digerde = "other-pair" in sinif
        elif digerde and "selected-damage" in sinif and li.text(strip=True):
            diger.append(li.text(strip=True))
    agir = None
    for li in agac.css(".classifiedInfo li"):
        t = _kucuk(li.text(separator=" ", strip=True))
        if "ağır hasar" in t:
            agir = True if "evet" in t else False if "hayır" in t else None
    return _sonuc(parcalar, diger=diger, agir_hasar=agir)


def hasar_bul(site: str, html: str) -> dict | None:
    if site == "arabam":
        return arabam_hasar(html)
    if site == "sahibinden":
        return sahibinden_hasar(html)
    return None
