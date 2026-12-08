"""Sitelerden gelen ham metinleri tek biçime çevirir."""

import re
from datetime import date

_TR = str.maketrans({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "I": "i", "İ": "i",
    "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
    "â": "a", "î": "i", "û": "u",
})


def anahtar(s: str | None) -> str:
    """Karşılaştırma anahtarı: küçük harf, Türkçe karakter sade, harf/rakam dışı → tire."""
    if not s:
        return ""
    s = s.translate(_TR).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def _sayi(s: str) -> int | None:
    rakamlar = re.sub(r"\D", "", s)
    return int(rakamlar) if rakamlar else None


def tl_coz(s: str | None) -> int | None:
    """'184.000 TL' → 184000. TL değilse (döviz) ya da sayı yoksa None."""
    if not s:
        return None
    if not re.search(r"\bTL\b|₺", s, re.IGNORECASE):
        return None
    return _sayi(s)


def km_coz(s: str | None) -> int | None:
    if not s:
        return None
    return _sayi(s)


def yakit_coz(s: str | None) -> str | None:
    a = anahtar(s)
    if not a:
        return None
    if "lpg" in a:
        return "benzin_lpg"
    if "hibrit" in a or "hybrid" in a:
        return "hibrit"
    if "elektrik" in a:
        return "elektrik"
    if "dizel" in a or "diesel" in a:
        return "dizel"
    if "benzin" in a:
        return "benzin"
    return None


def vites_coz(s: str | None) -> str | None:
    a = anahtar(s)
    if not a:
        return None
    if "yari" in a:
        return "yari_otomatik"
    if "otomatik" in a:
        return "otomatik"
    if a in ("duz", "manuel"):
        return "duz"
    return None


def satici_coz(s: str | None) -> str | None:
    a = anahtar(s)
    if not a:
        return None
    if "yetkili" in a:
        return "yetkili_bayi"
    if "galeri" in a:
        return "galeri"
    if "sahibinden" in a:
        return "sahibinden"
    return None


_AYLAR = {
    "ocak": 1, "subat": 2, "mart": 3, "nisan": 4, "mayis": 5, "haziran": 6,
    "temmuz": 7, "agustos": 8, "eylul": 9, "ekim": 10, "kasim": 11, "aralik": 12,
}


def tarih_coz(s: str | None) -> date | None:
    """'08 Aralık 2026' → date(2026, 12, 8)."""
    parcalar = anahtar(s).split("-")
    if len(parcalar) != 3 or parcalar[1] not in _AYLAR:
        return None
    try:
        return date(int(parcalar[2]), _AYLAR[parcalar[1]], int(parcalar[0]))
    except ValueError:
        return None
