"""API istek ve yanıt şemaları."""

import re
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.filtreler import AramaFiltreleri
from app.tarama.ayarlar import AramaTaramaAyarlari, ProgramSatiri

_SAAT = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class AramaLinkleri(BaseModel):
    arabam_ozel: list[str] = []
    sahibinden: list[str] = []


class AramaGirdi(BaseModel):
    ad: str = Field(min_length=1, max_length=200)
    filtreler: AramaFiltreleri = AramaFiltreleri()
    linkler: AramaLinkleri = AramaLinkleri()
    saatler: list[str] = ["09:00", "20:00"]
    bildirim: bool = True
    aktif: bool = True
    otomatik: bool = False
    program: list[ProgramSatiri] = []
    tarama_ayarlari: AramaTaramaAyarlari = AramaTaramaAyarlari()

    @field_validator("saatler")
    @classmethod
    def _saat(cls, v: list[str]) -> list[str]:
        for s in v:
            if not _SAAT.match(s):
                raise ValueError(f"geçersiz saat: {s} (SS:DD olmalı)")
        return sorted(set(v))


class AramaCikti(AramaGirdi):
    id: int
    arabam_linkleri: list[str]
    yerel_filtreler: list[str]
    son_kayit: datetime | None
    ilan_sayisi: int


class YakalamaGirdi(BaseModel):
    arama_id: int
    kaynak: Literal["arabam", "sahibinden"]
    sayfa_url: str
    veri: dict


class YakalamaCikti(BaseModel):
    durum: str
    okunan: int
    yeni: int
    fiyat_degisen: int
    dusen: int
    filtre_disi: int
    atlanan: int
    site_toplam: int | None
    sayfa_no: int | None
    site_toplam_sayfa: int | None
    hata_mesaji: str | None


class YakalamaSatiri(BaseModel):
    id: int
    arama_id: int
    arama_adi: str
    kaynak: str
    sayfa_url: str
    sayfa_no: int | None
    site_toplam: int | None
    okunan: int
    yeni: int
    fiyat_degisen: int
    filtre_disi: int
    atlanan: int
    durum: str
    hata_mesaji: str | None
    zaman: datetime


class IlanOzet(BaseModel):
    id: int
    kaynak: str
    kaynak_ilan_no: str
    url: str
    model_adi: str | None
    marka: str | None
    model: str | None
    seri: str | None
    yil: int | None
    km: int | None
    yakit: str | None
    vites: str | None
    renk: str | None
    son_fiyat: int
    ilk_fiyat: int
    onceki_fiyat: int | None
    dusus_yuzde: float | None
    il: str | None
    ilce: str | None
    satici_tipi: str | None
    resim_url: str | None
    ilan_tarihi: date | None
    ilk_gorulme: datetime
    son_gorulme: datetime
    gun: int
    yeni: bool
    takip: bool
    ilgilenmiyorum: bool
    adil_deger: int | None = None
    sapma_yuzde: float | None = None
    arac_ilan_sayisi: int = 1
    ilgilenmeme_nedeni: str | None = None
    satildi: bool = False
    kisisel_puan: int | None = None  # takip/red kararlarına göre 0-100
    uymayan: list[str] = []  # öğrenilen tercihlere uymayan yönler
    hasar: dict | None = None  # site + açıklama birleşik boya/değişen (hasar.birlestir)
    hasar_ihlal: list[str] = []  # hasar tercihine uymayan parçalar / kurallar
    detay_eksik: bool = False  # detay sayfası hiç taranmadı: açıklama ve hasar bilgisi yok
    risk_rozetleri: list[dict] = []  # risk.rozetler: hasar satırının kapsamadığı riskler
    risk_sinifi: str = "bilinmiyor"  # risk.sinif: sıralama sınıfı


class DegerlemeBilgi(BaseModel):
    adil_deger: int
    alt: int
    ust: int
    sapma_yuzde: float
    orneklem: int
    uyari: str | None


class DegerlemeYetersiz(BaseModel):
    orneklem: int
    gereken: int


class AciklamaBilgi(BaseModel):
    durum: str
    kaynak: str
    alanlar: dict
    hata: str | None
    zaman: datetime
    bulgular: list[dict] = []  # alıntılı bulgular (bulgular.cikar)
    ozet: str | None = None  # yapay zekâ özeti
    ozet_kaynak: str | None = None
    ham_metin: str | None = None  # en son görülen orijinal açıklama
    surum_sayisi: int = 0  # açıklamanın kaç farklı hali görüldü


class AciklamaCikti(AciklamaBilgi):
    ilan_id: int


class IlanListesi(BaseModel):
    toplam: int
    ogeler: list[IlanOzet]
    hasar_gizlenen: int = 0  # hasar tercihi nedeniyle gizlenen (diğer filtrelere uyan) ilan sayısı


class FiyatNoktasi(BaseModel):
    zaman: datetime
    fiyat: int
    ilan_id: int | None = None
    kaynak: str | None = None


class AracIlani(BaseModel):
    """Aynı aracın (ya da olası aynı aracın) başka bir ilanı."""
    id: int
    kaynak: str
    url: str
    model_adi: str | None
    yil: int | None
    km: int | None
    renk: str | None
    il: str | None
    son_fiyat: int
    ilk_gorulme: datetime
    son_gorulme: datetime


class AramaKisa(BaseModel):
    id: int
    ad: str


class IlanDetay(IlanOzet):
    notu: str | None
    risk: dict | None = None  # risk.hesapla: konu başına kaynaklar, dayanak, güven ve çelişkiler
    fiyat_gecmisi: list[FiyatNoktasi]  # aynı aracın tüm ilanlarından birleşik
    ayni_arac: list[AracIlani] = []
    olasi_ayni: list[AracIlani] = []
    arac_gun: int | None = None  # aracın ilk ilanından bu yana gün
    aramalar: list[AramaKisa]
    degerleme: DegerlemeBilgi | None = None
    degerleme_yetersiz: DegerlemeYetersiz | None = None
    aciklama: AciklamaBilgi | None = None
    fotograflar: "FotografOzeti | None" = None


class BelgeOkumasi(BaseModel):
    url: str
    sira: int
    aktif: bool  # sayfada hâlâ var mı
    okuma: dict | None
    zaman: datetime | None


class FotografOzeti(BaseModel):
    toplam: int
    analiz_edilen: int
    bekleyen: int
    hatali: int
    siniflar: dict[str, int]
    ekspertiz: list[BelgeOkumasi]
    tramer: list[BelgeOkumasi]
    calisiyor: bool
    model: str
    zaman: datetime | None


class IlanGuncelle(BaseModel):
    takip: bool | None = None
    ilgilenmiyorum: bool | None = None
    ilgilenmeme_nedeni: Literal["pahali", "km_yuksek", "hasarli", "renk", "konum", "satici", "satilmis",
                                "diger"] | None = None
    notu: str | None = None


class SoruListesi(BaseModel):
    kural: list[str]
    ai: list[str] | None
    ai_kullanilabilir: bool


class TaramaIsiCikti(BaseModel):
    id: int
    arama_id: int | None
    arama_adi: str | None
    site: str
    mod: str
    tetikleyen: str
    durum: str
    sebep: str | None
    ilerleme: str | None
    devam_istendi: bool
    iptal_istendi: bool
    planlanan: datetime
    baslangic: datetime | None
    bitis: datetime | None
    sayfa_sayisi: int
    ilan_okunan: int
    yeni: int
    fiyat_degisen: int
    detay_acilan: int
    analiz_edilen: int
    aciklama_okunamayan: int


class SonrakiTarama(BaseModel):
    arama_adi: str
    zaman: datetime
    mod: str


class Rozet(BaseModel):
    tur: str  # agir_hasar | kullanim | degisen | boyali | hasarsiz | tramer | celiski
    metin: str
    ton: Literal["iyi", "dikkat", "kotu", "notr"]
    aciklama: str | None = None  # alıntı ya da çelişkinin kendisi


class PanelFirsati(IlanOzet):
    rozetler: list[Rozet] = []


class PanelCikti(BaseModel):
    yeni_sayisi: int
    dusen_sayisi: int
    firsat_sayisi: int
    firsatlar: list[PanelFirsati]  # detayı ve hasarı bilinen, piyasaya göre en ucuz ilanlar
    eksik_detay_sayisi: int  # yayında, detayı hiç taranmamış ilan
    son_taramalar: list[TaramaIsiCikti]
    aktif_tarama: TaramaIsiCikti | None
    sonraki_tarama: SonrakiTarama | None


class ElleTaramaGirdi(BaseModel):
    arama_id: int
    mod: Literal["hizli", "detayli", "eksik"]  # eksik: yalnız detayı eksik ilanlar
    siteler: list[Literal["arabam", "sahibinden"]] = Field(min_length=1)
    zorla: bool = False


class EksikDetaySatiri(BaseModel):
    arama_id: int
    arama_adi: str
    site: str
    adet: int
