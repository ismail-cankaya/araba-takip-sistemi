"""Tarayıcıda açılan sayfanın ne olduğu, sonuç sayfası adresleri ve ilan açıklamasının okunması."""

import re
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from selectolax.lexbor import LexborHTMLParser as HTMLParser

SayfaTuru = Literal["liste", "detay", "giris", "dogrulama", "bilinmiyor"]

ACIKLAMA_SECICILERI = {
    "arabam": ["#tab-description", ".tab-description"],
    "sahibinden": ["#classifiedDescription", ".classifiedDescription"],
}
EN_AZ_ACIKLAMA = 20
EN_COK_ACIKLAMA = 20000
SAHIBINDEN_SAYFA = 20


def sayfa_turu(site: str, url: str, baslik: str, metin_basi: str, html: str) -> SayfaTuru:
    kucuk = (metin_basi or "").lower()
    yol = urlparse(url).path
    if url.startswith("https://secure.sahibinden.com/giris") or "giriş yapmanız gerekmektedir" in kucuk:
        return "giris"
    agac = HTMLParser(html or "")
    if (re.search(r"bir dakika lütfen|just a moment|access to this page has been denied", baslik or "", re.I)
            or "tarayıcınızı kontrol ediyoruz" in kucuk
            or "bağlantınız kontrol ediliyor" in kucuk
            or (site == "sahibinden" and yol.startswith("/cs/"))
            # "Basılı Tut" bot doğrulaması: kullanıcı ekrandan geçer, biz basmayız
            or agac.css_first("#px-captcha, .px-captcha-container") is not None):
        return "dogrulama"
    if site == "arabam":
        if ("window.model" in html or "id=\"model-data\"" in html) and "\"Documents\"" in html:
            return "liste"
        if "/ilan/" in yol and agac.css_first("#tab-description") is not None:
            return "detay"
    elif site == "sahibinden":
        if agac.css_first("#searchResultsTable") is not None:
            return "liste"
        if agac.css_first("#classifiedDescription") is not None or agac.css_first(".classifiedDetail") is not None:
            return "detay"
    return "bilinmiyor"


def sayfa_url(site: str, taban_url: str, sayfa_no: int) -> str:
    p = urlparse(taban_url)
    if site == "arabam":
        params = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k != "page"]
        if sayfa_no > 1:
            params.append(("page", str(sayfa_no)))
    else:
        params = parse_qsl(p.query, keep_blank_values=True)
        boyut = next((int(v) for k, v in params if k == "pagingSize" and v.isdigit()), SAHIBINDEN_SAYFA)
        params = [(k, v) for k, v in params if k != "pagingOffset"]
        if sayfa_no > 1:
            params.append(("pagingOffset", str((sayfa_no - 1) * boyut)))
    return urlunparse(p._replace(query=urlencode(params)))


def aciklama_bul(site: str, html: str) -> str | None:
    agac = HTMLParser(html or "")
    for secici in ACIKLAMA_SECICILERI.get(site, []):
        el = agac.css_first(secici)
        if el is None:
            continue
        # satır sonları korunur (ham metin saklanır); satır içi boşluklar sadeleşir
        satirlar = [re.sub(r"\s+", " ", s).strip() for s in el.text(separator="\n").split("\n")]
        metin = re.sub(r"\n{3,}", "\n\n", "\n".join(satirlar)).strip()
        metin = re.sub(r"^açıklama\b\s*", "", metin, flags=re.I)
        if len(metin) >= EN_AZ_ACIKLAMA:
            return metin[:EN_COK_ACIKLAMA]
    return None
