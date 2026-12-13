"""Boya / değişen / tramer: site bölümlerini ayrıştırma, açıklamayla birleştirme, tercih ihlalleri.

Parçalar 13 standart ekspertiz parçasına eşlenir. Kaynaklar birbirinin bildirdiği hasarı silemez: her konuda
kötü olan alınır ve fark `cakismalar`a yazılır (satıcı beyanı ile site ya da ekspertiz çelişebilir).
"""
import json
import logging
import re
from datetime import datetime, timezone

from selectolax.lexbor import LexborHTMLParser as HTMLParser
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HasarTercihi, Ilan, IlanDetayi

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


_KATEGORILER = [("degisen_parcalar", "degisen"), ("boyali_parcalar", "boyali"), ("lokal_boyali_parcalar", "lokal")]
# Eşlenemeyen adlar yalnızca kaportayla ilgiliyse "diğer"e girer; açıklamadaki bakım kalemleri
# ("akü değişti", "lastikler yeni") boya/değişen değildir.
KAPORTA = re.compile(r"çam|kapı|kapak|kaput|tampon|tavan|bagaj|direk|podye|marşpiyel|şasi|panel|bel ?alt|"
                      r"d[ıi][sş]tan|taraf|kaporta|davlumbaz|ayna|kasa|boya")


def _aciklama_tramer(a: dict) -> int | None:
    if a.get("tramer_tutari") is not None:
        return a["tramer_tutari"]
    return 0 if a.get("hasar_kaydi") is False else None


_KOTULUK = {"orijinal": 0, "lokal": 1, "boyali": 2, "degisen": 3}
_BEYAN = {"boyali": "boyasız", "lokal": "boyasız", "degisen": "değişensiz"}


def _tl(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " TL"


def aciklama_girdisi(alanlar: dict | None) -> dict | None:
    """Saklanan açıklama analizini birleştirmeye hazırlar.

    Sürüm 2'den önceki analizlerde model, parça geçmeyen metinler için boş liste ve "hasar kaydı yok" döndürüyordu;
    bunlar açık beyandan ayırt edilemediğinden bilinmiyor (None) sayılır. Metin yeniden tarandığında analiz yenilenir.
    """
    if alanlar is None or (alanlar.get("surum") or 1) >= 2:
        return alanlar
    a = dict(alanlar)
    for alan, _ in _KATEGORILER:
        if a.get(alan) == []:
            a[alan] = None
    for alan in ("hasar_kaydi", "agir_hasar"):
        if a.get(alan) is False:
            a[alan] = None
    return a


def birlestir(site: dict | None, aciklama: dict | None) -> dict | None:
    """Site bölümü ile açıklama analizini birleştirir.

    Hiçbir kaynak ötekinin bildirdiği hasarı silemez: aynı parça için kötü olan durum, tramer için büyük olan tutar,
    ağır hasar için "var" alınır; fark `cakismalar`a yazılır. Satıcının açıklaması ("boyasız", "hatasız") sitedeki
    ya da ekspertizdeki hasarı yalanlıyorsa bu da bir çakışmadır, parçayı temizlemez.
    Bir kategori ancak açıkça boşsa ("değişensiz") ya da standart bir parçaya eşlenen bir ad içeriyorsa "açıklama bu
    konuda konuşuyor" sayılır; bakım kalemleri ("akü", "lastikler") sayılmaz. Yönü belirsiz kaporta adları
    ("sağ çamurluk") "diğer"e yazılır.
    """
    if site is None and aciklama is None:
        return None
    site_parcalar = dict((site or {}).get("parcalar") or {})
    parcalar = dict(site_parcalar)
    diger = list((site or {}).get("diger") or [])
    cakismalar: list[str] = []
    a = aciklama or {}
    kategoriler = []  # (durum, açıkça boş, eşlenen parçalar, eşlenemeyen kaporta adları)
    for alan, durum in _KATEGORILER:
        liste = a.get(alan)
        eslenen, belirsiz = [], []
        for ad in liste or []:
            p = parca_anahtari(ad)
            if p is not None:
                eslenen.append(p)
            elif KAPORTA.search(_kucuk(ad)):
                belirsiz.append(ad)
        kategoriler.append((durum, liste == [], eslenen, belirsiz))
    anilan = {p for _, _, eslenen, _ in kategoriler for p in eslenen}
    belirsiz_durumlar = {durum for durum, _, _, belirsiz in kategoriler if belirsiz}

    for durum, bos, eslenen, belirsiz in kategoriler:
        diger.extend(f"{ad} ({DURUM_ADLARI[durum]})" for ad in belirsiz)
        for p in eslenen:
            onceki = site_parcalar.get(p)
            if onceki is not None and onceki != durum:
                cakismalar.append(f"{PARCA_ADLARI[p]}: sitede {DURUM_ADLARI[onceki]}, açıklamada {DURUM_ADLARI[durum]}")
            if _KOTULUK[durum] > _KOTULUK.get(parcalar.get(p), -1):
                parcalar[p] = durum
        for p, d in site_parcalar.items():
            if d != durum or p in anilan:
                continue
            if bos:
                cakismalar.append(f"Açıklamada {_BEYAN[durum]} deniyor; sitede {DURUM_ADLARI[d]}: {PARCA_ADLARI[p]}")
            elif eslenen and not belirsiz:
                cakismalar.append(f"Sitede {DURUM_ADLARI[d]}: {PARCA_ADLARI[p]}; açıklamada geçmiyor")

    s = site or {}
    st, at = s.get("tramer"), _aciklama_tramer(a)
    tramer = max((t for t in (st, at) if t is not None), default=None)
    if st is not None and at is not None and st != at:
        cakismalar.append(f"Tramer: sitede {_tl(st)}, açıklamada {_tl(at)}")
    sa, aa = s.get("agir_hasar"), a.get("agir_hasar")
    agir = True if True in (sa, aa) else False if False in (sa, aa) else None
    if sa is not None and aa is not None and sa != aa:
        cakismalar.append(f"Ağır hasar: sitede {'var' if sa else 'yok'}, açıklamada {'var' if aa else 'yok'}")
    kaynaklar = (["site"] if site is not None else []) + (["aciklama"] if aciklama is not None else [])
    tam_site = len(site_parcalar) == len(PARCALAR)  # site 13 parçanın hepsini bildiriyorsa
    durumlar = set(parcalar.values())
    return {"parcalar": {p: parcalar[p] for p in PARCALAR if p in parcalar}, "diger": diger, "tramer": tramer,
            "agir_hasar": agir, "cakismalar": cakismalar, "kaynaklar": kaynaklar,
            # bütün araç için bilinen: açıklama açıkça söylüyor ya da site tüm parçaları bildiriyor
            "boyasiz": (not durumlar & {"boyali", "lokal"} and not belirsiz_durumlar & {"boyali", "lokal"}
                        and (a.get("boyali_parcalar") == [] or tam_site)),
            "degisensiz": ("degisen" not in durumlar and "degisen" not in belirsiz_durumlar
                           and (a.get("degisen_parcalar") == [] or tam_site))}


VARSAYILAN_TERCIH = {"parcalar": {}, "en_cok_degisen": None, "en_cok_boyali": None, "tramer_ust": None,
                     "agir_hasar": False, "eylem": "isaretle"}


def ihlaller(h: dict | None, t: dict) -> list[str]:
    """Tercihe uymayan yönler; bilinmeyen değer hiçbir kuralı ihlal etmez. Lokal boya serbesttir."""
    if not h:
        return []
    parcalar = h.get("parcalar") or {}
    kurallar = t.get("parcalar") or {}
    sonuc = [p for p in PARCALAR if (kurallar.get(p) == "degisen" and parcalar.get(p) == "degisen")
             or (kurallar.get(p) == "boya" and parcalar.get(p) in ("degisen", "boyali"))]
    sayilar = {d: sum(1 for v in parcalar.values() if v == d) for d in ("degisen", "boyali")}
    if t.get("en_cok_degisen") is not None and sayilar["degisen"] > t["en_cok_degisen"]:
        sonuc.append("degisen_sayisi")
    if t.get("en_cok_boyali") is not None and sayilar["boyali"] > t["en_cok_boyali"]:
        sonuc.append("boyali_sayisi")
    if t.get("tramer_ust") is not None and h.get("tramer") is not None and h["tramer"] > t["tramer_ust"]:
        sonuc.append("tramer")
    if t.get("agir_hasar") and h.get("agir_hasar") is True:
        sonuc.append("agir_hasar")
    return sonuc


# --- saklama ---
def guncelle(session: Session, ilan: Ilan) -> None:
    """Site bölümü ve açıklama analizinden `ilan.hasar`ı yeniden hesaplar."""
    d = session.get(IlanDetayi, ilan.id)
    ilan.hasar = birlestir(ilan.site_hasar, aciklama_girdisi(d.alanlar) if d else None)
    session.flush()
    from app import risk  # risk hasar'ı içe aktarır
    risk.guncelle(session, ilan)


def site_kaydet(session: Session, ilan: Ilan, site: dict, simdi: datetime) -> None:
    ilan.site_hasar = {**site, "zaman": simdi.isoformat()}
    guncelle(session, ilan)


def tercih_getir(session: Session) -> dict:
    kayit = session.get(HasarTercihi, 1)
    return {**VARSAYILAN_TERCIH, **(kayit.degerler if kayit else {})}


def tercih_kaydet(session: Session, t: dict) -> dict:
    degerler = {k: t.get(k, v) for k, v in VARSAYILAN_TERCIH.items()}
    kayit = session.get(HasarTercihi, 1)
    if kayit:
        kayit.degerler, kayit.zaman = degerler, datetime.now(timezone.utc)
    else:
        session.add(HasarTercihi(id=1, degerler=degerler, zaman=datetime.now(timezone.utc)))
    session.flush()
    return tercih_getir(session)


def gizli_idler(session: Session, tercih: dict) -> set[int]:
    """"Gizle" seçiliyse tercihe uymayan ilanlar; takipteki ve hasar bilgisi olmayan ilan hiç gizlenmez."""
    if tercih.get("eylem") != "gizle":
        return set()
    from app import risk  # risk hasar'ı içe aktarır
    satirlar = session.scalars(select(Ilan).where(Ilan.hasar.is_not(None) | Ilan.risk.is_not(None), Ilan.takip.is_(False)))
    return {i.id for i in satirlar if ihlaller(risk.etkin_hasar(i), tercih)}
