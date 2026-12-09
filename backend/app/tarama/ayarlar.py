"""Otomatik tarama programı ve ayarları: şemalar, genel ayarların ve site oturum durumunun saklanması."""

import json
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.orm import Session

from app.models import SistemAnahtari

SAAT = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
Site = Literal["arabam", "sahibinden"]
GENEL_ANAHTAR = "tarama_ayarlari"


def _saat_dogrula(v: str) -> str:
    if not SAAT.match(v):
        raise ValueError(f"geçersiz saat: {v} (SS:DD olmalı)")
    return v


class ProgramSatiri(BaseModel):
    gunler: list[int] = Field(min_length=1)  # 0=Pzt … 6=Paz
    saat: str
    mod: Literal["hizli", "detayli"]
    siteler: list[Site] = Field(min_length=1)

    @field_validator("gunler")
    @classmethod
    def _gunler(cls, v: list[int]) -> list[int]:
        if any(g < 0 or g > 6 for g in v):
            raise ValueError("gün 0 (Pzt) ile 6 (Paz) arasında olmalı")
        return sorted(set(v))

    @field_validator("saat")
    @classmethod
    def _saat(cls, v: str) -> str:
        return _saat_dogrula(v)

    @field_validator("siteler")
    @classmethod
    def _siteler(cls, v: list[str]) -> list[str]:
        return sorted(set(v))


class AramaTaramaAyarlari(BaseModel):
    azami_sayfa: int = Field(3, ge=1, le=20)
    azami_detay: int = Field(50, ge=0, le=200)
    detay_secimi: list[Literal["yeni", "fiyat_degisen", "analizsiz", "hepsi"]] = [
        "yeni", "fiyat_degisen", "analizsiz"]
    erken_dur: bool = True


class GenelTaramaAyarlari(BaseModel):
    siteler: dict[str, bool] = {"arabam": True, "sahibinden": True}
    sayfa_bekleme: tuple[int, int] = (20, 40)
    detay_bekleme: tuple[int, int] = (15, 30)
    en_az_aralik_saat: float = Field(3, ge=0)
    gunluk_sayfa: int = Field(40, ge=0)
    gunluk_detay: int = Field(200, ge=0)
    sessiz_baslangic: str = "00:00"
    sessiz_bitis: str = "07:00"
    kullanici_bekleme_dk: int = Field(30, ge=1)

    @field_validator("sessiz_baslangic", "sessiz_bitis")
    @classmethod
    def _saat(cls, v: str) -> str:
        return _saat_dogrula(v)

    @model_validator(mode="after")
    def _beklemeler(self):
        for ad in ("sayfa_bekleme", "detay_bekleme"):
            en_az, en_cok = getattr(self, ad)
            if en_az < 0 or en_az > en_cok:
                raise ValueError(f"{ad}: en az, en çoktan büyük olamaz")
        return self


def _oku(session: Session, ad: str) -> dict:
    kayit = session.get(SistemAnahtari, ad)
    return json.loads(kayit.deger) if kayit else {}


def _yaz(session: Session, ad: str, deger: dict) -> None:
    kayit = session.get(SistemAnahtari, ad)
    metin = json.dumps(deger, ensure_ascii=False)
    if kayit is None:
        session.add(SistemAnahtari(ad=ad, deger=metin))
    else:
        kayit.deger = metin
    session.flush()


def genel_oku(session: Session) -> GenelTaramaAyarlari:
    return GenelTaramaAyarlari.model_validate(_oku(session, GENEL_ANAHTAR))


def genel_yaz(session: Session, a: GenelTaramaAyarlari) -> None:
    _yaz(session, GENEL_ANAHTAR, a.model_dump(mode="json"))


def oturum_oku(session: Session, site: str) -> dict:
    return _oku(session, f"oturum_{site}")


def oturum_yaz(session: Session, site: str, **alanlar) -> None:
    _yaz(session, f"oturum_{site}", {**oturum_oku(session, site), **alanlar})
