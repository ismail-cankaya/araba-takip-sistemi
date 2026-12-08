"""sahibinden.com: eklentinin gönderdiği sonuç tablosu HTML'ini okur.

Keşif (8 Aralık 2026): site normal tarayıcıda da doğrulama ekranı gösterdiği için tablo
yapısı doğrulanamadı. Ayrıştırıcı bilinen işaretlemeye göre yazıldı: `tr.searchResultsItem[data-id]`,
sütun başlıkları `thead` içinde; başlık yoksa hücre sınıflarına düşülür. İlk gerçek kayıtta
yapı farklıysa `YapiDegisti` ile açıkça hata verir.

Kişisel veri okunmaz: ilan başlığı (satıcı adı içerebilir) kullanılmaz.
"""

import re

from selectolax.lexbor import LexborHTMLParser as HTMLParser, LexborNode as Node

from app.filtreler import IlanVerisi
from app.kaynaklar.ortak import SayfaSonucu, YapiDegisti
from app.normalize import anahtar, km_coz, tl_coz

KAYNAK = "sahibinden"
SITE = "https://www.sahibinden.com"

# başlık anahtarı → alan
_BASLIKLAR = {
    "marka": "marka", "seri": "seri", "model": "model", "yil": "yil", "km": "km",
    "renk": "renk", "fiyat": "fiyat", "ilan-tarihi": "tarih", "il-ilce": "konum",
}


def _metin(n: Node | None) -> str:
    return n.text(separator=" ", strip=True) if n is not None else ""


def _sutun_haritasi(tablo: Node) -> dict[str, int] | None:
    basliklar = tablo.css("thead tr td, thead tr th")
    if not basliklar:
        return None
    harita = {}
    for i, h in enumerate(basliklar):
        alan = _BASLIKLAR.get(anahtar(_metin(h)))
        if alan:
            harita[alan] = i
    return harita or None


def _hucreler_sinifla(satir: Node) -> dict[str, Node | None]:
    etiket = satir.css("td.searchResultsTagAttributeValue")
    ozellik = satir.css("td.searchResultsAttributeValue")
    return {
        "marka": etiket[0] if len(etiket) > 0 else None,
        "seri": etiket[1] if len(etiket) > 1 else None,
        "model": etiket[2] if len(etiket) > 2 else None,
        "yil": ozellik[0] if len(ozellik) > 0 else None,
        "km": ozellik[1] if len(ozellik) > 1 else None,
        "renk": ozellik[2] if len(ozellik) > 2 else None,
        "fiyat": satir.css_first("td.searchResultsPriceValue"),
        "konum": satir.css_first("td.searchResultsLocationValue"),
    }


def _hucreler_basliktan(satir: Node, harita: dict[str, int]) -> dict[str, Node | None]:
    tdler = satir.css("td")
    return {alan: (tdler[i] if i < len(tdler) else None) for alan, i in harita.items()}


def _konum(n: Node | None) -> tuple[str | None, str | None]:
    if n is None:
        return None, None
    html = n.html or ""
    parcalar = [p.strip() for p in re.split(r"<br\s*/?>", re.sub(r"^<td[^>]*>|</td>$", "", html)) if p.strip()]
    parcalar = [HTMLParser(p).text(strip=True) for p in parcalar]
    parcalar = [p for p in parcalar if p]
    if len(parcalar) >= 2:
        return parcalar[0], parcalar[1]
    tek = _metin(n).split()
    return (tek[0] if tek else None), (" ".join(tek[1:]) or None)


def _yil(s: str) -> int | None:
    m = re.search(r"\b(19|20)\d{2}\b", s)
    return int(m.group(0)) if m else None


def ayristir(veri: dict) -> SayfaSonucu:
    agac = HTMLParser(veri.get("html") or "")
    tablo = agac.css_first("#searchResultsTable") or agac.css_first("table.searchResultsTable")
    if tablo is None:
        raise YapiDegisti("sahibinden.com ilan tablosu bulunamadı (doğrulama ekranında olabilirsiniz)")
    harita = _sutun_haritasi(tablo)
    sonuc = SayfaSonucu(site_toplam=_toplam(veri.get("toplam_metni")))
    for satir in tablo.css("tr.searchResultsItem"):
        no = satir.attributes.get("data-id")
        if not no:
            continue  # reklam / yerel tanıtım satırı
        h = _hucreler_basliktan(satir, harita) if harita else _hucreler_sinifla(satir)
        fiyat_metni = _metin(h.get("fiyat"))
        fiyat = tl_coz(fiyat_metni)
        if fiyat_metni and fiyat is None:
            sonuc.atlanan += 1
            continue
        yil, km = _yil(_metin(h.get("yil"))), km_coz(_metin(h.get("km")))
        if fiyat is None or yil is None or km is None:
            sonuc.eksik_alanli += 1
            continue
        link = satir.css_first("a.classifiedTitle") or satir.css_first("a[href*='/ilan/']")
        href = (link.attributes.get("href") if link else "") or ""
        img = satir.css_first("img")
        resim = (img.attributes.get("data-src") or img.attributes.get("src")) if img else None
        marka, seri_sutunu, model_sutunu = (_metin(h.get(a)) or None for a in ("marka", "seri", "model"))
        il, ilce = _konum(h.get("konum"))
        sonuc.ilanlar.append(IlanVerisi(
            kaynak=KAYNAK,
            kaynak_ilan_no=no,
            url=href if href.startswith("http") else SITE + href,
            model_adi=" ".join(x for x in (marka, seri_sutunu, model_sutunu) if x) or None,
            marka=marka,
            model=seri_sutunu,  # sahibinden "Seri" = bizim model (Clio)
            seri=model_sutunu,  # sahibinden "Model" = bizim seri/paket (1.2 Joy)
            yil=yil,
            km=km,
            fiyat=fiyat,
            yakit=None,
            vites=None,
            kasa=None,
            renk=_metin(h.get("renk")) or None,
            il=il,
            ilce=ilce,
            satici_tipi=None,
            resim_url=resim,
            ilan_tarihi=None,
        ))
    return sonuc


def _toplam(metin: str | None) -> int | None:
    if not metin:
        return None
    m = re.search(r"(\d[\d.]*)\s*ilan", metin)
    return int(m.group(1).replace(".", "")) if m else None
