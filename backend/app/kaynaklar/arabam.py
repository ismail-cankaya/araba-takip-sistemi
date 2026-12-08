"""arabam.com: eklentinin gönderdiği `window.model` verisini okur, aramadan site linki üretir.

Keşif (8 Aralık 2026): arama sonuç sayfası `window.model` içinde `Total`, `TotalPages`, `Page`,
`Documents[]` taşır. Filtre parametreleri: minPrice/maxPrice, minkm/maxkm, minYear/maxYear,
fuel, gear, bodytype, color, membertype, sort, take. Marka/model adres yolundadır:
/ikinci-el/otomobil/{marka-model}. Çoklu değerli parametre biçimi ve il filtresi doğrulanmadı.

Kişisel veri okunmaz: Title, Firm, MemberId, Plate, ChassisNumber kullanılmaz.
"""

from urllib.parse import urlencode

from app.filtreler import AramaFiltreleri, IlanVerisi
from app.kaynaklar.ortak import SayfaSonucu, YapiDegisti
from app.normalize import anahtar, km_coz, satici_coz, tarih_coz, tl_coz, vites_coz, yakit_coz

KAYNAK = "arabam"
SITE = "https://www.arabam.com"
TABAN = f"{SITE}/ikinci-el/otomobil"

YAKIT = {"benzin": "Benzin", "dizel": "Dizel", "benzin_lpg": "LPG", "hibrit": "Hibrit", "elektrik": "Elektrik"}
VITES = {"duz": "Düz", "otomatik": "Otomatik", "yari_otomatik": "Yarı Otomatik"}
SATICI = {"sahibinden": "Sahibinden", "galeri": "Galeriden", "yetkili_bayi": "Yetkili Bayiden"}

# Adrese çevrilebilen filtreler; geri kalan dolu filtreler yalnızca yerelde uygulanır.
_ADRESTE = {"markalar", "modeller", "yil_min", "yil_max", "km_min", "km_max", "fiyat_min",
            "fiyat_max", "yakitlar", "vitesler", "satici_tipleri", "kasalar", "renkler"}


def _ozellik(dok: dict, ad: str) -> str | None:
    for p in dok.get("DetailedProperties") or []:
        if p.get("Key") == ad:
            return p.get("Value")
    return None


def _renk(dok: dict) -> str | None:
    for p in dok.get("PropertyListWithKey") or []:
        if p.get("Name") == "Renk":
            return p.get("Description")
    props = dok.get("Properties") or []
    return props[1] if len(props) > 1 else None


def _light(dok: dict, i: int) -> str | None:
    light = dok.get("LightDetailProperties") or []
    return light[i] if len(light) > i else None


def _dokuman_oku(dok: dict) -> IlanVerisi | str:
    """IlanVerisi ya da atlama nedeni ('tl_degil' / 'eksik')."""
    fiyat = tl_coz(dok.get("FormattedPrice"))
    if dok.get("FormattedPrice") and fiyat is None:
        return "tl_degil"
    no, km, yil = dok.get("Id"), km_coz(dok.get("Km")), dok.get("Year")
    if not no or fiyat is None or km is None or not yil:
        return "eksik"
    kategoriler = [k.get("Name") for k in dok.get("Categories") or []]
    marka = kategoriler[1] if len(kategoriler) > 1 else None
    model = kategoriler[2] if len(kategoriler) > 2 else None
    seri = " ".join(k for k in kategoriler[3:] if k) or None
    foto = dok.get("PhotoPath")
    url = dok.get("Url") or ""
    return IlanVerisi(
        kaynak=KAYNAK,
        kaynak_ilan_no=str(no),
        url=url if url.startswith("http") else SITE + url,
        model_adi=dok.get("ModelName"),
        marka=marka,
        model=model,
        seri=seri,
        yil=int(yil),
        km=km,
        fiyat=fiyat,
        yakit=yakit_coz(_ozellik(dok, "Yakıt tipi") or _light(dok, 2)),
        vites=vites_coz(_ozellik(dok, "Vites tipi") or _light(dok, 3)),
        kasa=None,
        renk=_renk(dok),
        il=dok.get("City"),
        ilce=dok.get("Town"),
        satici_tipi=satici_coz(_ozellik(dok, "İlan Sahibi") or _light(dok, 4)),
        resim_url=foto.replace("{0}", "240x180") if foto else None,
        ilan_tarihi=tarih_coz(dok.get("StartedAtString")),
    )


def ayristir(veri: dict) -> SayfaSonucu:
    dokumanlar = veri.get("Documents")
    if not isinstance(dokumanlar, list):
        raise YapiDegisti("arabam.com sayfasında ilan listesi (Documents) yok")
    sonuc = SayfaSonucu(
        site_toplam=veri.get("Total"),
        sayfa_no=veri.get("Page"),
        site_toplam_sayfa=veri.get("TotalPages"),
    )
    for dok in dokumanlar:
        okunan = _dokuman_oku(dok)
        if okunan == "tl_degil":
            sonuc.atlanan += 1
        elif okunan == "eksik":
            sonuc.eksik_alanli += 1
        else:
            sonuc.ilanlar.append(okunan)
    return sonuc


def _parametreler(f: AramaFiltreleri) -> list[tuple[str, str]]:
    p: list[tuple[str, str]] = []
    for ad, deger in (
        ("minYear", f.yil_min), ("maxYear", f.yil_max),
        ("minkm", f.km_min), ("maxkm", f.km_max),
        ("minPrice", f.fiyat_min), ("maxPrice", f.fiyat_max),
    ):
        if deger is not None:
            p.append((ad, str(deger)))
    for ad, secilen, esleme in (
        ("fuel", f.yakitlar, YAKIT),
        ("gear", f.vitesler, VITES),
        ("membertype", f.satici_tipleri, SATICI),
    ):
        p += [(ad, esleme[s]) for s in secilen if s in esleme]
    p += [("bodytype", k) for k in f.kasalar]
    p += [("color", r) for r in f.renkler]
    p += [("sort", "startedAt.desc"), ("take", "50")]
    return p


def link_uret(f: AramaFiltreleri, marka_yollari: dict[str, str] | None = None) -> list[str]:
    """Aramanın arabam.com sonuç sayfası linkleri (model ya da marka başına bir link)."""
    sorgu = urlencode(_parametreler(f))
    marka_yollari = marka_yollari or {}
    if f.modeller:
        yollar = [f"otomobil/{m.replace('/', '-')}" for m in f.modeller]
    elif f.markalar:
        yollar = [marka_yollari.get(m, f"otomobil/{anahtar(m)}") for m in f.markalar]
    else:
        yollar = ["otomobil"]
    return [f"{SITE}/ikinci-el/{yol}?{sorgu}" for yol in yollar]


def yerel_filtreler(f: AramaFiltreleri) -> list[str]:
    """Doldurulmuş ama adrese çevrilemeyen filtre adları."""
    dolu = [ad for ad, deger in f.model_dump().items() if deger not in (None, [], "")]
    return [ad for ad in dolu if ad not in _ADRESTE]


def markalari_ozetle(facets: list) -> dict:
    """`window.facets` içinden marka listesi."""
    markalar = []
    try:
        alt = facets[0]["Items"][0]["SubCategories"]
    except (IndexError, KeyError, TypeError):
        return {"markalar": []}
    for k in alt:
        if k.get("IsBrand") and k.get("Name"):
            markalar.append({"ad": k["Name"], "anahtar": anahtar(k["Name"]), "yol": k.get("AbsoluteUrl")})
    return {"markalar": markalar}
