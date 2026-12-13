"""Birleşik risk profili (Aşama 3).

Her konu için kaynaklar ayrı tutulur: site (detay sayfasının boya/değişen bölümü), açıklama (metin analizi ve
alıntılı bulgular), ekspertiz görseli ve tramer görseli (fotoğraf analizi). Değer olarak kaynakların en kötüsü
alınır; dayanak ve güven öncelik sırasından gelir: belge > site > açıklama. Kaynaklar ayrışırsa çelişki gerekçesiyle
yazılır. Hiçbir kaynağın bilgi vermediği konu "belirsiz" kalır; sonuç "hasarsız" ancak 13 parçanın hepsi biliniyorsa
çıkar.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import hasar
from app.hasar import DURUM_ADLARI, PARCA_ADLARI, PARCALAR
from app.models import Ilan, IlanDetayi, IlanFotografi

SURUM = 1
ONCELIK = ["ekspertiz", "tramer_gorseli", "site", "aciklama"]  # belge > site > açıklama
GUVEN = {"ekspertiz": "yuksek", "tramer_gorseli": "yuksek", "site": "yuksek", "aciklama": "orta"}
KAYNAK_ADLARI = {"ekspertiz": "ekspertiz görseli", "tramer_gorseli": "tramer görseli", "site": "site",
                 "aciklama": "açıklama"}
_KOTULUK = {"orijinal": 0, "lokal": 1, "boyali": 2, "degisen": 3}
_TUR = {"orijinal": "orijinal", "lokal": "boya", "boyali": "boya", "degisen": "degisen"}  # çelişki karşılaştırması
KULLANIM_KOTULUK = {"hususi": 0, "ticari": 1, "kiralik": 2, "taksi": 3}
NOT_TURLERI = ("airbag", "motor", "sanzuman", "km", "hasar_kaydi", "ekspertiz")
TRAMER_PAYI = 0.05  # görseldeki kuruşlu toplam ile sitedeki yuvarlak tutar aynı sayılsın


def _dayanak(kaynaklar: dict, deger) -> str:
    return next(k for k in ONCELIK if kaynaklar.get(k) == deger)


def _parca(kaynaklar: dict) -> dict:
    bilinen = {k: v for k, v in kaynaklar.items() if v is not None}
    if not bilinen:
        return {"durum": None, "kaynaklar": {}, "dayanak": None, "guven": "belirsiz", "celiski": None}
    durum = max(bilinen.values(), key=_KOTULUK.__getitem__)
    dayanak = _dayanak(bilinen, durum)
    celiski = None
    if len({_TUR[v] for v in bilinen.values()}) > 1:
        celiski = ", ".join(f"{KAYNAK_ADLARI[k]}: {DURUM_ADLARI[bilinen[k]]}" for k in ONCELIK if k in bilinen)
    return {"durum": durum, "kaynaklar": bilinen, "dayanak": dayanak, "guven": GUVEN[dayanak], "celiski": celiski}


def _ekspertiz_parcalari(okumalar: list[dict]) -> dict[str, str]:
    """Okunabilir raporların parça başına en kötüsü (aynı aracın iki raporu varsa kötü olan kalır)."""
    sonuc: dict[str, str] = {}
    for o in okumalar:
        if not o.get("okunabilir"):
            continue
        for p, d in (o.get("parcalar") or {}).items():
            if p in PARCALAR and d in _KOTULUK and _KOTULUK[d] > _KOTULUK.get(sonuc.get(p), -1):
                sonuc[p] = d
    return sonuc


def _tramer_gorseli(okumalar: list[dict]) -> float | None:
    tutarlar = [o["toplam"] for o in okumalar if o.get("okunabilir") and o.get("toplam")]
    if tutarlar:
        return max(tutarlar)
    return 0 if any(o.get("okunabilir") and o.get("hasar_kaydi_yok") for o in okumalar) else None


def _tramer(kaynaklar: dict) -> dict:
    bilinen = {k: v for k, v in kaynaklar.items() if v is not None}
    if not bilinen:
        return {"tutar": None, "kaynaklar": {}, "dayanak": None, "guven": "belirsiz", "celiski": None}
    tutar = max(bilinen.values())
    yakin = {k for k, v in bilinen.items() if abs(v - tutar) <= max(100, tutar * TRAMER_PAYI)}
    dayanak = next(k for k in ONCELIK if k in yakin)
    celiski = None
    if len(yakin) < len(bilinen):
        celiski = ", ".join(f"{KAYNAK_ADLARI[k]}: {_tl(bilinen[k])}" for k in ONCELIK if k in bilinen)
    return {"tutar": tutar, "kaynaklar": bilinen, "dayanak": dayanak, "guven": GUVEN[dayanak], "celiski": celiski}


def _tl(n: float) -> str:
    return f"{round(n):,}".replace(",", ".") + " TL"


def hesapla(site: dict | None, aciklama_alanlari: dict | None, bulgular: list | None,
            ekspertizler: list[dict], tramerler: list[dict]) -> dict | None:
    """Kaynaklardan risk profili; hiçbir kaynak yoksa None."""
    bulgular = bulgular or []
    if site is None and aciklama_alanlari is None and not bulgular and not ekspertizler and not tramerler:
        return None
    s = site or {}
    a = hasar.birlestir(None, hasar.aciklama_girdisi(aciklama_alanlari)) if aciklama_alanlari else None
    site_parcalar = s.get("parcalar") or {}
    site_tam = len(site_parcalar) == len(PARCALAR)
    a_parcalar = (a or {}).get("parcalar") or {}
    a_temiz = bool(a and a.get("boyasiz") and a.get("degisensiz"))
    eks = _ekspertiz_parcalari(ekspertizler)

    parcalar = {}
    for p in PARCALAR:
        parcalar[p] = _parca({
            "ekspertiz": eks.get(p),
            "site": site_parcalar.get(p, "orijinal" if site_tam else None),
            "aciklama": a_parcalar.get(p, "orijinal" if a_temiz else None),
        })

    # parçası belli olmayan hasar ("birkaç parça boyalı", "sağ çamurluk"): hangi parça bilinmez ama hasar vardır
    adlar = {f" ({ad})": d for d, ad in DURUM_ADLARI.items() if d != "orijinal"}
    belirsiz_hasar = []
    for x in (a or {}).get("diger") or []:
        durum = next((d for son, d in sorted(adlar.items(), key=lambda t: -len(t[0])) if x.endswith(son)), None)
        if durum:
            belirsiz_hasar.append({"ad": x[: -len(f" ({DURUM_ADLARI[durum]})")], "durum": durum, "kaynak": "aciklama"})

    tramer = _tramer({"tramer_gorseli": _tramer_gorseli(tramerler), "site": s.get("tramer"),
                      "aciklama": (a or {}).get("tramer")})

    agir_kaynak = {"site": s.get("agir_hasar"), "aciklama": (a or {}).get("agir_hasar")}
    for b in bulgular:
        if b.get("tur") == "agir_hasar" and isinstance(b.get("deger"), bool):
            agir_kaynak["aciklama"] = agir_kaynak["aciklama"] or b["deger"]
    agir_bilinen = {k: v for k, v in agir_kaynak.items() if v is not None}
    agir = True if True in agir_bilinen.values() else False if agir_bilinen else None

    kullanimlar = [b for b in bulgular if b.get("tur") == "kullanim" and b.get("deger") in KULLANIM_KOTULUK]
    en_kotu = max(kullanimlar, key=lambda b: KULLANIM_KOTULUK[b["deger"]], default=None)
    kullanim = ({"deger": en_kotu["deger"], "alinti": en_kotu.get("alinti"), "kaynak": "aciklama",
                 "guven": en_kotu.get("guven") or "orta"} if en_kotu else
                {"deger": None, "alinti": None, "kaynak": None, "guven": "belirsiz"})

    notlar = [{"tur": b["tur"], "deger": b.get("deger"), "alinti": b.get("alinti"), "ton": b.get("ton")}
              for b in bulgular if b.get("tur") in NOT_TURLERI]

    celiskiler = [f"{PARCA_ADLARI[p]}: {v['celiski']}" for p, v in parcalar.items() if v["celiski"]]
    if tramer["celiski"]:
        celiskiler.append(f"Tramer: {tramer['celiski']}")
    if len(set(agir_bilinen.values())) > 1:
        celiskiler.append("Ağır hasar: " + ", ".join(
            f"{KAYNAK_ADLARI[k]}: {'var' if v else 'yok'}" for k, v in agir_bilinen.items()))

    durumlar = [v["durum"] for v in parcalar.values()]
    tum_durumlar = set(durumlar) | {b["durum"] for b in belirsiz_hasar}
    if agir:
        sinif = "agir"
    elif "degisen" in tum_durumlar:
        sinif = "degisenli"
    elif {"boyali", "lokal"} & tum_durumlar:
        sinif = "boyali"
    elif all(d == "orijinal" for d in durumlar):
        sinif = "hasarsiz"
    else:
        sinif = "bilinmiyor"
    kullanilan = sorted({k for v in parcalar.values() for k in v["kaynaklar"]} | set(tramer["kaynaklar"])
                        | ({"aciklama"} if bulgular else set()), key=ONCELIK.index)
    return {
        "surum": SURUM, "sinif": sinif, "parcalar": parcalar,
        "bilinen_parca": sum(d is not None for d in durumlar), "belirsiz_hasar": belirsiz_hasar,
        "tramer": tramer, "agir_hasar": {"deger": agir, "kaynaklar": agir_bilinen}, "kullanim": kullanim,
        "notlar": notlar, "celiskiler": celiskiler, "kaynaklar": kullanilan,
        "belirsiz": [k for k, bos in (("parcalar", any(d is None for d in durumlar)), ("tramer", tramer["tutar"] is None),
                                     ("agir_hasar", agir is None), ("kullanim", kullanim["deger"] is None)) if bos],
    }


def belge_okumalari(session: Session, ilan_id: int) -> tuple[list[dict], list[dict]]:
    """Ekspertiz ve tramer okumaları; sayfadan kalkan belge fotoğrafları da sayılır (satıcı raporu silmiş olabilir)."""
    satirlar = session.execute(select(IlanFotografi.sinif, IlanFotografi.okuma).where(
        IlanFotografi.ilan_id == ilan_id, IlanFotografi.durum == "tamam",
        IlanFotografi.sinif.in_(("ekspertiz_raporu", "tramer_ekrani")), IlanFotografi.okuma.is_not(None))).all()
    return ([o for s, o in satirlar if s == "ekspertiz_raporu"], [o for s, o in satirlar if s == "tramer_ekrani"])


def guncelle(session: Session, ilan: Ilan) -> None:
    d = session.get(IlanDetayi, ilan.id)
    eks, tra = belge_okumalari(session, ilan.id)
    ilan.risk = hesapla(ilan.site_hasar, d.alanlar if d else None, d.bulgular if d else None, eks, tra)
    session.flush()
