"""Serbest metinle arama: "2018 sonrası, dizel Passat, 1,5 milyon altı" → arama filtreleri.

Önce kural tabanlı ayrıştırılır; model (bulut ya da Ollama) yalnızca kuralın boş bıraktığı alanları doldurur
ve yanıtı izinli değerlere göre süzülür: bilinmeyen marka/il atılır, metinde geçmeyen model ve metindeki
sayılarla açıklanamayan sayılar alınmaz. Sonuç forma doldurulur, kullanıcı görüp kaydeder.
"""
import json
import logging
import re

from app import aciklama, ai, hasar
from app.config import ayarlar
from app.filtreler import AramaFiltreleri
from app.normalize import anahtar
from app.sabitler import ILLER, KASALAR, RENKLER, SATICI_TIPLERI, VITESLER, YAKITLAR, YAYGIN_MARKALAR

log = logging.getLogger(__name__)

_SAYI = r"(\d{1,3}(?:[.\s]\d{3})+|\d+(?:,\d+)?)"
_YIL = r"(?<![\d.,])((?:19|20)\d{2})(?![\d.,])"
_OLUMSUZ = r"\s*(?:olmas[ıi]n|istemiyorum|olmaz)"
_CEVRILEMEZ = ["ekspertizli", "garantili"]
_KASA_SOZLUK = {"sedan": ["Sedan"], "hatchback": ["Hatchback/3", "Hatchback/5"], "hb": ["Hatchback/3", "Hatchback/5"],
                "suv": ["SUV"], "station-wagon": ["Station wagon"], "sw": ["Station wagon"], "mpv": ["MPV"],
                "coupe": ["Coupe"], "kupe": ["Coupe"], "cabrio": ["Cabrio"], "pick-up": ["Pick-up"],
                "pikap": ["Pick-up"], "panelvan": ["Panelvan"], "roadster": ["Roadster"]}


def _kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _sayi(s: str) -> float:
    return float(re.sub(r"[.\s]", "", s).replace(",", "."))


def _bosalt(t: str, m: re.Match) -> str:
    return t[: m.start()] + " " * (m.end() - m.start()) + t[m.end():]


def _yon(sonrasi: str) -> str:
    """Sayının ardından gelen birkaç kelimeye göre üst sınır mı alt sınır mı."""
    s = sonrasi[:20]
    if re.search(r"en fazla|alt|az\b|max|kadar", s):
        return "ust"
    if re.search(r"üst|üzer|fazla|en az|min", s):
        return "alt"
    return "ust"


def _sayilari_cikar(t: str, f: dict) -> str:
    for m in list(re.finditer(_YIL + r"\s*[-–]\s*" + _YIL, t)):
        f["yil_min"], f["yil_max"] = int(m.group(1)), int(m.group(2))
        t = _bosalt(t, m)
    for m in list(re.finditer(_YIL + r"\s*(?:ve\s+)?(sonras[ıi]|üzeri|üstü|\+|öncesi|altı)", t)):
        olumsuz = re.match(_OLUMSUZ, t[m.end():])
        if not olumsuz:
            alan = "yil_max" if m.group(2) in ("öncesi", "altı") else "yil_min"
            f[alan] = int(m.group(1))
        t = _bosalt(t, m)
    for m in list(re.finditer(_YIL + r"\s*model", t)):
        if f["yil_min"] is None and f["yil_max"] is None:
            f["yil_min"] = f["yil_max"] = int(m.group(1))
        t = _bosalt(t, m)

    km_desenleri = [_SAYI + r"\s*(bin)?\s*km\S*", r"km\S*\s*" + _SAYI + r"\s*(bin)?\S*"]
    for desen in km_desenleri:
        for m in list(re.finditer(desen, t)):
            deger = int(_sayi(m.group(1)) * (1000 if m.group(2) else 1))
            f["km_max" if _yon(t[m.end():]) == "ust" else "km_min"] = deger
            t = _bosalt(t, m)

    birim = r"\s*(milyon|bin)?\s*(?:tl|lira|₺)?"
    for m in list(re.finditer(_SAYI + r"\s*[-–]\s*" + _SAYI + birim, t)):
        if m.group(3) or re.search(r"tl|lira|₺", m.group(0)):
            carpan = {"milyon": 1_000_000, "bin": 1000}.get(m.group(3), 1)
            f["fiyat_min"], f["fiyat_max"] = int(_sayi(m.group(1)) * carpan), int(_sayi(m.group(2)) * carpan)
            t = _bosalt(t, m)
    for m in list(re.finditer(_SAYI + birim, t)):
        carpan = {"milyon": 1_000_000, "bin": 1000}.get(m.group(2), 1)
        deger = int(_sayi(m.group(1)) * carpan)
        para = bool(m.group(2)) or bool(re.search(r"tl|lira|₺", m.group(0)))
        if not para and deger < 10000:
            continue
        f["fiyat_max" if _yon(t[m.end():]) == "ust" else "fiyat_min"] = deger
        t = _bosalt(t, m)
    return t


# --- Hasar istekleri ---
# "Boyasız", "tramer 20 bin altı" gibi istekler arama filtresi değil; tüm listeye uygulanan hasar tercihine
# önerilir. Tutarlar fiyat sanılmasın diye bu ifadeler sayılardan önce metinden silinir.

_YOK = r"(?:yok|olmas[ıi]n|istemiyorum)"
_AGIR = r"ağır hasar(?:s[ıi]z| kay[ıi]ts[ıi]z| kayd[ıi] " + _YOK + r"| kay[ıi]tl[ıi] " + _YOK + r"|l[ıi] " + _YOK + \
    r"| " + _YOK + ")"
_TRAMER_YOK = r"tramers[ıi]z|tramer(?: kayd[ıi])? " + _YOK + r"|hasar kay[ıi]ts[ıi]z|hasar kayd[ıi] " + _YOK
_PARA = r"\s*(milyon|bin)?\w*(?:\s*(?:tl|lira|₺))?"
_TRAMER_TUTAR = [
    r"tramer\w*(?: kayd[ıi])?\s*(?:en fazla|en çok|max|maksimum)?\s*" + _SAYI + _PARA + r"(?:\s*(?:alt[ıi]\w*|kadar|max))?",
    r"(?:en fazla\s*)?" + _SAYI + _PARA + r"(?:\s*(?:kadar|alt[ıi]\w*|max))?\s+tramer\w*",
]
_BOYA_YOK = r"boyas[ıi]z|boyas[ıi] " + _YOK + r"|boya(?:l[ıi])?(?: parça)? " + _YOK
_DEGISEN_YOK = r"değişensiz|değişeni " + _YOK + r"|değişen(?: parça)? " + _YOK + r"|değişmemiş"
_PARCA = r"((?:(?:sağ|sol|ön|arka)\s+){0,3})(kaput|tavan|bagaj|tampon|kap[ıi]|çamurluk)(lar|ler)?\w*\s+(" + \
    _BOYA_YOK + r"|orijinal|orjinal|" + _DEGISEN_YOK + ")"
_SAYILI = [
    r"(?:en fazla|en çok|max|maksimum)\s*(\d+)\s*(?:parça\s*)?(değişen|boya)\w*",
    r"(\d+)\s*(?:parça\s*)?(değişen|boya)\w*\s*(?:kadar|olabilir|olsun|kabul)\w*",
]
_TEMIZ = r"hatas[ıi]z|hasars[ıi]z|kazas[ıi]z|orijinal|orjinal"


def _parcalar(yon: str, kok: str, cogul: bool) -> list[str]:
    kok = "kapı" if kok in ("kapı", "kapi") else kok
    if not cogul or kok in ("kaput", "tavan", "bagaj"):
        p = hasar.parca_anahtari(f"{yon} {kok}")
        return [p] if p else []
    tur = {"kapı": "kapi", "çamurluk": "camurluk", "tampon": "tampon"}[kok]
    sozcukler = set(yon.split())
    adaylar = [p for p in hasar.PARCALAR if p.endswith(tur)]
    for s, parca in (("sağ", "sag_"), ("sol", "sol_"), ("ön", "on_"), ("arka", "arka_")):
        if s in sozcukler:
            adaylar = [p for p in adaylar if parca in p]
    return adaylar


def hasar_ayikla(t: str) -> tuple[dict, list[str], list[str], str]:
    """Küçük harfli metinden hasar tercihi önerisi: (öneri, tanınan ifadeler, çevrilemeyenler, kalan metin)."""
    oneri: dict = {}
    taninan, cevrilemeyen = [], []

    def tara(desen, isle):
        nonlocal t
        for m in list(re.finditer(desen, t)):
            if isle(m) is not False:
                taninan.append(m.group(0).strip())
            t = _bosalt(t, m)

    def tutar(m):
        deger = int(_sayi(m.group(1)) * {"milyon": 1_000_000, "bin": 1000}.get(m.group(2), 1))
        oneri["tramer_ust"] = deger

    def parca(m):
        kurali = "degisen" if "değiş" in m.group(4) else "boya"
        bulunan = _parcalar(m.group(1), m.group(2), bool(m.group(3)))
        if not bulunan:
            cevrilemeyen.append(f"{m.group(0).strip()} (hangi parça olduğu anlaşılmadı)")
            return False
        for p in bulunan:
            oneri.setdefault("parcalar", {})[p] = kurali

    def sayili(m):
        n = int(m.group(1))
        if n <= len(hasar.PARCALAR):
            oneri["en_cok_degisen" if m.group(2) == "değişen" else "en_cok_boyali"] = n

    tara(_AGIR, lambda m: oneri.update(agir_hasar=True))
    tara(_TRAMER_YOK, lambda m: oneri.update(tramer_ust=0))
    for desen in _TRAMER_TUTAR:
        tara(desen, tutar)
    tara(_PARCA, parca)
    for desen in _SAYILI:
        tara(desen, sayili)
    tara(_TEMIZ, lambda m: oneri.update(en_cok_degisen=0, en_cok_boyali=0))
    tara(_DEGISEN_YOK, lambda m: oneri.update(en_cok_degisen=0))
    tara(_BOYA_YOK, lambda m: oneri.update(en_cok_boyali=0))
    if "parcalar" in oneri:
        oneri["parcalar"] = {p: oneri["parcalar"][p] for p in hasar.PARCALAR if p in oneri["parcalar"]}
    return oneri, taninan, cevrilemeyen, t


def hasar_aciklamalari(oneri: dict) -> list[str]:
    """Öneriyi kullanıcıya gösterilecek kısa cümlelere çevirir."""
    sonuc = [f"{hasar.PARCA_ADLARI[p]}: {'değişen olmasın' if k == 'degisen' else 'boya da olmasın'}"
             for p, k in (oneri.get("parcalar") or {}).items()]
    for alan, ad in (("en_cok_degisen", "değişen"), ("en_cok_boyali", "boyalı")):
        n = oneri.get(alan)
        if n is not None:
            sonuc.append(f"{ad.capitalize()} parça olmasın" if n == 0 else f"En fazla {n} {ad} parça")
    if oneri.get("tramer_ust") is not None:
        sonuc.append("Tramer kaydı olmasın" if oneri["tramer_ust"] == 0
                     else f"Tramer en fazla {oneri['tramer_ust']:,} TL".replace(",", "."))
    if oneri.get("agir_hasar"):
        sonuc.append("Ağır hasar kayıtlı olmasın")
    return sonuc


def _var(norm: str, ad: str) -> bool:
    a = anahtar(ad)
    return bool(a) and f"-{a}-" in norm


def kural_cevir(metin: str, markalar: dict[str, str], modeller: dict[str, dict[str, str]]) -> tuple[dict, list[str]]:
    """Kural tabanlı çeviri: (filtreler sözlüğü, filtreye çevrilemeyen istekler)."""
    f = AramaFiltreleri().model_dump()
    t = _kucuk(metin)
    cevrilemeyen = []
    for s in _CEVRILEMEZ:
        if s in t and not any(s in c for c in cevrilemeyen):
            cevrilemeyen.append(s)
    _, _, hasar_cevrilemeyen, t = hasar_ayikla(t)
    cevrilemeyen += hasar_cevrilemeyen
    t = _sayilari_cikar(t, f)
    norm = f"-{anahtar(t)}-"

    if "-lpg" in norm:
        f["yakitlar"] = ["benzin_lpg"]
    elif _var(norm, "benzin") or _var(norm, "benzinli"):
        f["yakitlar"] = ["benzin"]
    for kelimeler, deger in ((("dizel", "diesel", "motorin"), "dizel"), (("hibrit", "hybrid"), "hibrit"),
                             (("elektrik", "elektrikli"), "elektrik")):
        if any(_var(norm, k) for k in kelimeler) and deger not in f["yakitlar"]:
            f["yakitlar"].append(deger)

    if _var(norm, "yarı otomatik"):
        f["vitesler"] = ["yari_otomatik"]
    elif _var(norm, "otomatik"):
        f["vitesler"] = ["otomatik"]
    if any(_var(norm, k) for k in ("manuel", "düz vites", "düz")):
        f["vitesler"].append("duz")

    for k, kasalar in _KASA_SOZLUK.items():
        if f"-{k}-" in norm:
            f["kasalar"] += [x for x in kasalar if x not in f["kasalar"]]

    kalan = norm
    for renk in sorted(RENKLER, key=len, reverse=True):
        if _var(kalan, renk):
            f["renkler"].append(renk)
            kalan = kalan.replace(f"-{anahtar(renk)}-", "-")
    f["renkler"].sort(key=lambda r: t.find(_kucuk(r)) if _kucuk(r) in t else 999)
    f["iller"] = [il["ad"] for il in ILLER if _var(norm, il["ad"])]

    if _var(norm, "sahibinden"):
        f["satici_tipleri"].append("sahibinden")
    if _var(norm, "galeri") or _var(norm, "galeriden"):
        f["satici_tipleri"].append("galeri")
    if _var(norm, "yetkili bayi") or _var(norm, "yetkili bayiden"):
        f["satici_tipleri"].append("yetkili_bayi")

    for marka, ms in modeller.items():
        for model in ms:
            if f"-{model}-" in norm:
                f["modeller"].append(f"{marka}/{model}")
    model_markalari = {m.split("/")[0] for m in f["modeller"]}
    f["markalar"] = [m for m in markalar if f"-{m}-" in norm and m not in model_markalari]
    return f, cevrilemeyen


# --- Model ile tamamlama ---

SISTEM = (
    "Türkiye'de ikinci el araba arayan birinin cümlesini arama filtrelerine çeviriyorsun. Yalnızca cümlede "
    "açıkça istenen alanları doldur, diğerlerini boş bırak. Marka ve model anahtarlarını küçük harf, Türkçe "
    "karaktersiz ve boşluk yerine tire ile yaz (ör. volkswagen, mercedes-benz/c-serisi). İzinli değerler: "
    f"yakitlar {[y['anahtar'] for y in YAKITLAR]}, vitesler {[v['anahtar'] for v in VITESLER]}, "
    f"satici_tipleri {[s['anahtar'] for s in SATICI_TIPLERI]}, kasalar {KASALAR}, renkler {RENKLER}, "
    "iller: Türkiye il adları. Fiyatlar TL, km tam sayı."
)
_LISTE = {"type": "array", "items": {"type": "string"}}
_SAYI_ALAN = {"type": ["integer", "null"]}
SEMA = {
    "type": "object",
    "properties": {
        "markalar": _LISTE, "modeller": _LISTE, "yakitlar": _LISTE, "vitesler": _LISTE, "kasalar": _LISTE,
        "renkler": _LISTE, "iller": _LISTE, "satici_tipleri": _LISTE,
        "yil_min": _SAYI_ALAN, "yil_max": _SAYI_ALAN, "km_min": _SAYI_ALAN, "km_max": _SAYI_ALAN,
        "fiyat_min": _SAYI_ALAN, "fiyat_max": _SAYI_ALAN,
    },
    "additionalProperties": False,
}


def _ollama(metin: str) -> dict:
    with aciklama.ollama_istemcisi() as c:
        r = c.post(f"{ayarlar.ollama_url.rstrip('/')}/api/chat", json={
            "model": ayarlar.ollama_model,
            "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": metin}],
            "format": SEMA, "stream": False, "options": {"temperature": 0},
        })
        r.raise_for_status()
        return json.loads(r.json()["message"]["content"])


def _model_sor(metin: str) -> tuple[dict | None, str | None]:
    denemeler = []
    if ai.yapilandirildi():
        denemeler.append((f"bulut:{ayarlar.anthropic_model}", lambda: ai.json_iste(SISTEM, metin, SEMA)))
    denemeler.append((f"ollama:{ayarlar.ollama_model}", lambda: _ollama(metin)))
    for kaynak, cagir in denemeler:
        try:
            ham = cagir()
        except Exception as e:  # model kapalı ya da bozuk yanıt: kural sonucu yeter
            log.warning("serbest arama modeli yanıt vermedi (%s): %s", kaynak, type(e).__name__)
            continue
        if isinstance(ham, dict):
            return ham, kaynak
    return None, None


def _sayi_metinde(deger: int, metin: str) -> bool:
    for m in re.findall(r"\d+(?:[.,]\d+)*", metin):
        try:
            n = _sayi(m) if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", m) else float(m.replace(",", "."))
        except ValueError:
            continue
        if any(abs(deger - n * c) < 1 for c in (1, 1000, 1_000_000)):
            return True
    return False


def _tamamla(f: dict, ham: dict, metin: str, markalar: dict[str, str], cevrilemeyen: list[str]) -> None:
    norm = f"-{anahtar(_kucuk(metin))}-"
    izinli = {
        "markalar": set(markalar), "yakitlar": {y["anahtar"] for y in YAKITLAR},
        "vitesler": {v["anahtar"] for v in VITESLER}, "satici_tipleri": {s["anahtar"] for s in SATICI_TIPLERI},
        "kasalar": set(KASALAR), "renkler": set(RENKLER), "iller": {il["ad"] for il in ILLER},
    }
    for alan, kume in izinli.items():
        deger = ham.get(alan)
        if not f[alan] and isinstance(deger, list):
            f[alan] = [x for x in dict.fromkeys(str(v) for v in deger) if x in kume]
    if not f["modeller"] and isinstance(ham.get("modeller"), list):
        tek_marka = [m for m in (ham.get("markalar") or []) if m in markalar]
        for v in ham["modeller"]:
            marka, _, model = str(v).partition("/")
            if not model and len(tek_marka) == 1:  # "passat" + markalar ["volkswagen"]
                marka, model = tek_marka[0], marka
            if marka in markalar and model and f"-{anahtar(model)}-" in norm:
                f["modeller"].append(f"{marka}/{anahtar(model)}")
            elif (model or marka) and f"-{anahtar(model or marka)}-" in norm:
                cevrilemeyen.append(f"{anahtar(model or marka)} (marka/model tanınmadı)")
    model_markalari = {m.split("/")[0] for m in f["modeller"]}
    f["markalar"] = [m for m in f["markalar"] if m not in model_markalari]
    sayi_alanlari = ("yil_min", "yil_max", "km_min", "km_max", "fiyat_min", "fiyat_max")
    kuralin = {f[a] for a in sayi_alanlari if f[a] is not None}  # "2015 sonrası" yil_max'a da yazılmasın
    for alan in sayi_alanlari:
        v = ham.get(alan)
        if (f[alan] is None and isinstance(v, int) and not isinstance(v, bool) and v > 0 and v not in kuralin
                and _sayi_metinde(v, metin)):
            f[alan] = v


def cevir(metin: str, markalar: dict[str, str], modeller: dict[str, dict[str, str]]) -> dict:
    markalar = {**{anahtar(m): m for m in YAYGIN_MARKALAR}, **markalar}
    f, cevrilemeyen = kural_cevir(metin, markalar, modeller)
    oneri, _, _, hasarsiz_metin = hasar_ayikla(_kucuk(metin))
    ham, kaynak = _model_sor(metin)
    if ham is not None:  # doğrulama hasar ifadeleri silinmiş metinle: tramer tutarı fiyat sanılmaz
        _tamamla(f, ham, hasarsiz_metin, markalar, cevrilemeyen)
    return {"filtreler": AramaFiltreleri.model_validate(f).model_dump(), "cevrilemeyen": cevrilemeyen,
            "kaynak": f"kural + {kaynak}" if kaynak else "kural",
            "hasar_onerisi": oneri or None, "hasar_aciklamalari": hasar_aciklamalari(oneri)}
