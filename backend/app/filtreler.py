"""Kullanıcının arama filtreleri ve okunan bir ilanın bu filtrelere uyup uymadığı."""

from dataclasses import dataclass
from datetime import date

from pydantic import BaseModel

from app.normalize import anahtar


class AramaFiltreleri(BaseModel):
    markalar: list[str] = []  # marka anahtarları, ör. "fiat"
    modeller: list[str] = []  # "marka-anahtar/model-anahtar", ör. "fiat/egea"
    yil_min: int | None = None
    yil_max: int | None = None
    km_min: int | None = None
    km_max: int | None = None
    fiyat_min: int | None = None
    fiyat_max: int | None = None
    yakitlar: list[str] = []
    vitesler: list[str] = []
    kasalar: list[str] = []
    renkler: list[str] = []
    iller: list[str] = []
    satici_tipleri: list[str] = []


@dataclass(frozen=True)
class IlanVerisi:
    kaynak: str
    kaynak_ilan_no: str
    url: str
    model_adi: str | None
    marka: str | None
    model: str | None
    seri: str | None
    yil: int | None
    km: int | None
    fiyat: int | None
    yakit: str | None
    vites: str | None
    kasa: str | None
    renk: str | None
    il: str | None
    ilce: str | None
    satici_tipi: str | None
    resim_url: str | None
    ilan_tarihi: date | None


def _aralik_disi(deger: int | None, alt: int | None, ust: int | None) -> bool:
    if deger is None:
        return False
    return (alt is not None and deger < alt) or (ust is not None and deger > ust)


def _kume_disi(deger: str | None, secilenler: list[str]) -> bool:
    if not secilenler or deger is None:
        return False
    return anahtar(deger) not in {anahtar(s) for s in secilenler}


def filtre_disi_nedenleri(ilan: IlanVerisi, f: AramaFiltreleri) -> list[str]:
    """İlanın uymadığı filtrelerin adları; boş liste = filtre içi.
    İlanda değeri bilinmeyen alan o filtreden ilanı elemez."""
    nedenler: list[str] = []
    if f.markalar and ilan.marka is not None and anahtar(ilan.marka) not in {anahtar(m) for m in f.markalar}:
        nedenler.append("marka")
    if f.modeller and ilan.marka is not None and ilan.model is not None:
        anahtar_ilan = f"{anahtar(ilan.marka)}/{anahtar(ilan.model)}"
        if anahtar_ilan not in {m.strip().lower() for m in f.modeller}:
            nedenler.append("model")
    if _aralik_disi(ilan.yil, f.yil_min, f.yil_max):
        nedenler.append("yil")
    if _aralik_disi(ilan.km, f.km_min, f.km_max):
        nedenler.append("km")
    if _aralik_disi(ilan.fiyat, f.fiyat_min, f.fiyat_max):
        nedenler.append("fiyat")
    for ad, deger, secilen in (
        ("yakit", ilan.yakit, f.yakitlar),
        ("vites", ilan.vites, f.vitesler),
        ("kasa", ilan.kasa, f.kasalar),
        ("renk", ilan.renk, f.renkler),
        ("il", ilan.il, f.iller),
        ("satici_tipi", ilan.satici_tipi, f.satici_tipleri),
    ):
        if _kume_disi(deger, secilen):
            nedenler.append(ad)
    return nedenler
