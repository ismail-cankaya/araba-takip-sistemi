"""Testler için yapay örnekler. Yapı, 8 Aralık 2026 keşfinde görülen sayfa yapısını taklit eder;
içindeki değerler uydurmadır, gerçek ilan verisi değildir."""

import copy

_ARABAM_DOKUMAN = {
    "Id": 46155307,
    "Url": "/ilan/galeriden-satilik-fiat-egea-1-3-multijet-easy/ornek-galeri-2022-fiat-egea/46155307",
    "Title": "ORNEK GALERI | 2022 FİAT EGEA TRAMERSİZ",
    "Firm": {"Id": 0, "FirmName": None, "FirmUrl": "ornek-galeri"},
    "MemberId": 12511329,
    "Plate": None,
    "ModelName": "Fiat Egea 1.3 Multijet Easy",
    "Year": 2022,
    "Km": "123.000 KM",
    "FormattedPrice": "760.000 TL",
    "City": "Mersin",
    "Town": "Mezitli",
    "LightDetailProperties": ["2022", "123.000 KM", "Dizel", "Düz", "Galeriden"],
    "Properties": ["123.000 KM", "Beyaz"],
    "PropertyListWithKey": [
        {"Key": 0, "Name": "Kilometre", "Description": "123.000 KM"},
        {"Key": 53, "Name": "Renk", "Description": "Beyaz"},
    ],
    "DetailedProperties": [
        {"Key": "Kilometre", "Value": "123.000 KM"},
        {"Key": "İlan Sahibi", "Value": "Galeriden"},
        {"Key": "Yakıt tipi", "Value": "Dizel"},
        {"Key": "Vites tipi", "Value": "Düz"},
    ],
    "Categories": [
        {"Name": "Otomobil", "IsBrand": False},
        {"Name": "Fiat", "IsBrand": True},
        {"Name": "Egea", "IsBrand": False},
        {"Name": "1.3 Multijet", "IsBrand": False},
        {"Name": "Easy", "IsBrand": False},
    ],
    "PhotoPath": "https://arbstorage.mncdn.com/ilanfotograflari/2026/12/08/46155307/abc_image_for_silan_46155307_{0}.jpg",
    "StartedAtString": "08 Aralık 2026",
}


def arabam_dokuman(**degisiklik) -> dict:
    d = copy.deepcopy(_ARABAM_DOKUMAN)
    for anahtar, deger in degisiklik.items():
        if deger is None:
            d.pop(anahtar, None)
        else:
            d[anahtar] = deger
    return d


def arabam_lpg(no: int, fiyat: int = 450000, yil: int = 2010, km: int = 180000) -> dict:
    """Test aramasına uyan (benzin+LPG) bir doküman."""
    return arabam_dokuman(
        Id=no,
        Url=f"/ilan/sahibinden-satilik-renault-clio-1-2-joy/ornek/{no}",
        ModelName="Renault Clio 1.2 Joy",
        Year=yil,
        Km=f"{km:,} KM".replace(",", "."),
        FormattedPrice=f"{fiyat:,} TL".replace(",", "."),
        City="Ankara",
        Town="Çankaya",
        LightDetailProperties=[str(yil), "x", "LPG & benzin", "Düz", "Sahibinden"],
        DetailedProperties=[
            {"Key": "Yakıt tipi", "Value": "LPG & benzin"},
            {"Key": "Vites tipi", "Value": "Düz"},
            {"Key": "İlan Sahibi", "Value": "Sahibinden"},
        ],
        Categories=[
            {"Name": "Otomobil", "IsBrand": False},
            {"Name": "Renault", "IsBrand": True},
            {"Name": "Clio", "IsBrand": False},
            {"Name": "1.2", "IsBrand": False},
            {"Name": "Joy", "IsBrand": False},
        ],
    )


def arabam_sayfa(dokumanlar: list[dict], toplam: int | None = None, sayfa: int = 1) -> dict:
    return {
        "Total": len(dokumanlar) if toplam is None else toplam,
        "TotalPages": 1,
        "Page": sayfa,
        "Documents": dokumanlar,
    }


SAHIBINDEN_BASLIK = """
<thead><tr>
  <td>&nbsp;</td><td>Marka</td><td>Seri</td><td>Model</td><td>İlan Başlığı</td>
  <td>Yıl</td><td>KM</td><td>Renk</td><td>Fiyat</td><td>İlan Tarihi</td><td>İl / İlçe</td>
</tr></thead>
"""


def sahibinden_satir(no, marka="Renault", seri="Clio", model="1.2 Joy", yil="2014",
                     km="168.000", renk="Beyaz", fiyat="455.000 TL", il="Ankara", ilce="Çankaya"):
    return f"""
<tr data-id="{no}" class="searchResultsItem">
  <td class="searchResultsLargeThumbnail"><a href="/ilan/vasita-otomobil-renault-ornek-{no}/detay"><img src="https://i0.shbdn.com/photos/x/thmb_{no}.jpg"></a></td>
  <td class="searchResultsTagAttributeValue">{marka}</td>
  <td class="searchResultsTagAttributeValue">{seri}</td>
  <td class="searchResultsTagAttributeValue">{model}</td>
  <td class="searchResultsTitleValue"><a class="classifiedTitle" href="/ilan/vasita-otomobil-renault-ornek-{no}/detay">AHMET BEYDEN TEMIZ CLIO</a></td>
  <td class="searchResultsAttributeValue">{yil}</td>
  <td class="searchResultsAttributeValue">{km}</td>
  <td class="searchResultsAttributeValue">{renk}</td>
  <td class="searchResultsPriceValue"><span>{fiyat}</span></td>
  <td class="searchResultsDateValue"><span>08 Aralık</span><span>2026</span></td>
  <td class="searchResultsLocationValue">{il}<br>{ilce}</td>
</tr>"""


REKLAM_SATIRI = '<tr class="searchResultsItem nativeAd"><td>Reklam</td></tr>'


def sahibinden_tablo(satirlar: list[str], baslik: bool = True) -> str:
    return (
        '<table id="searchResultsTable">'
        + (SAHIBINDEN_BASLIK if baslik else "")
        + "<tbody>" + "".join(satirlar) + "</tbody></table>"
    )
