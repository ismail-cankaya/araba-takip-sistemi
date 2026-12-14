from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Arama(Base):
    __tablename__ = "aramalar"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ad: Mapped[str] = mapped_column(String(200))
    filtreler: Mapped[dict] = mapped_column(JSONB, default=dict)
    # {"arabam_ozel": [...], "sahibinden": [...]}
    linkler: Mapped[dict] = mapped_column(JSONB, default=dict)
    saatler: Mapped[list] = mapped_column(JSONB, default=lambda: ["09:00", "20:00"])
    bildirim: Mapped[bool] = mapped_column(Boolean, default=True)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    otomatik: Mapped[bool] = mapped_column(Boolean, default=False)
    # [{"gunler": [0..6], "saat": "09:00", "mod": "hizli|detayli", "siteler": [...]}]
    program: Mapped[list] = mapped_column(JSONB, default=list)
    tarama_ayarlari: Mapped[dict] = mapped_column(JSONB, default=dict)
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    guncelleme: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    yakalamalar: Mapped[list["Yakalama"]] = relationship(
        back_populates="arama", cascade="all, delete-orphan", passive_deletes=True
    )


class Ilan(Base):
    __tablename__ = "ilanlar"
    __table_args__ = (UniqueConstraint("kaynak", "kaynak_ilan_no", name="uq_ilan_kaynak_no"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kaynak: Mapped[str] = mapped_column(String(20))
    kaynak_ilan_no: Mapped[str] = mapped_column(String(40))
    url: Mapped[str] = mapped_column(Text)
    model_adi: Mapped[str | None] = mapped_column(String(300))
    marka: Mapped[str | None] = mapped_column(String(100))
    marka_anahtar: Mapped[str | None] = mapped_column(String(100), index=True)
    model: Mapped[str | None] = mapped_column(String(100))
    model_anahtar: Mapped[str | None] = mapped_column(String(100))
    seri: Mapped[str | None] = mapped_column(String(200))
    yil: Mapped[int | None] = mapped_column(Integer)
    km: Mapped[int | None] = mapped_column(Integer)
    yakit: Mapped[str | None] = mapped_column(String(20))
    vites: Mapped[str | None] = mapped_column(String(20))
    kasa: Mapped[str | None] = mapped_column(String(50))
    renk: Mapped[str | None] = mapped_column(String(50))
    il: Mapped[str | None] = mapped_column(String(100))
    ilce: Mapped[str | None] = mapped_column(String(100))
    satici_tipi: Mapped[str | None] = mapped_column(String(20))
    resim_url: Mapped[str | None] = mapped_column(Text)
    ilan_tarihi: Mapped[date | None] = mapped_column(Date)
    ilk_gorulme: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    son_gorulme: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    son_fiyat: Mapped[int] = mapped_column(BigInteger)
    takip: Mapped[bool] = mapped_column(Boolean, default=False)
    ilgilenmiyorum: Mapped[bool] = mapped_column(Boolean, default=False)
    notu: Mapped[str | None] = mapped_column(Text)
    arac_id: Mapped[int | None] = mapped_column(ForeignKey("araclar.id", ondelete="SET NULL"), index=True)
    # "ilgilenmiyorum" derken seçilen neden (tercih.NEDENLER); kararlardan öğrenmek için
    ilgilenmeme_nedeni: Mapped[str | None] = mapped_column(String(20))
    satildi: Mapped[bool] = mapped_column(Boolean, default=False)  # kullanıcı "aradım, satılmış" dedi
    site_hasar: Mapped[dict | None] = mapped_column(JSONB)  # detay sayfasının boya/değişen bölümü
    risk: Mapped[dict | None] = mapped_column(JSONB)  # risk.hesapla: kaynak kaynak birleşik risk profili
    hasar: Mapped[dict | None] = mapped_column(JSONB)  # site + açıklama birleşimi (hasar.birlestir)
    detay_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # boşsa detay eksik

    fiyatlar: Mapped[list["FiyatGoruntusu"]] = relationship(
        back_populates="ilan",
        cascade="all, delete-orphan",
        order_by="FiyatGoruntusu.zaman",
        passive_deletes=True,
    )


class FiyatGoruntusu(Base):
    __tablename__ = "fiyat_goruntuleri"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ilan_id: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), index=True)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fiyat: Mapped[int] = mapped_column(BigInteger)

    ilan: Mapped[Ilan] = relationship(back_populates="fiyatlar")


class AramaIlan(Base):
    __tablename__ = "arama_ilan"

    arama_id: Mapped[int] = mapped_column(
        ForeignKey("aramalar.id", ondelete="CASCADE"), primary_key=True
    )
    ilan_id: Mapped[int] = mapped_column(
        ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True
    )
    ilk_eslesme: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    filtre_ici: Mapped[bool] = mapped_column(Boolean, default=True)


class Yakalama(Base):
    __tablename__ = "yakalamalar"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    arama_id: Mapped[int] = mapped_column(
        ForeignKey("aramalar.id", ondelete="CASCADE"), index=True
    )
    kaynak: Mapped[str] = mapped_column(String(20))
    sayfa_url: Mapped[str] = mapped_column(Text)
    sayfa_no: Mapped[int | None] = mapped_column(Integer)
    site_toplam: Mapped[int | None] = mapped_column(Integer)
    site_toplam_sayfa: Mapped[int | None] = mapped_column(Integer)
    okunan: Mapped[int] = mapped_column(Integer, default=0)
    yeni: Mapped[int] = mapped_column(Integer, default=0)
    fiyat_degisen: Mapped[int] = mapped_column(Integer, default=0)
    filtre_disi: Mapped[int] = mapped_column(Integer, default=0)
    atlanan: Mapped[int] = mapped_column(Integer, default=0)
    durum: Mapped[str] = mapped_column(String(10))  # tamam | hata
    hata_turu: Mapped[str | None] = mapped_column(String(30))
    hata_mesaji: Mapped[str | None] = mapped_column(Text)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    arama: Mapped[Arama] = relationship(back_populates="yakalamalar")


class MarkaModelAgaci(Base):
    __tablename__ = "marka_model_agaci"

    kaynak: Mapped[str] = mapped_column(String(20), primary_key=True)
    guncelleme: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    agac: Mapped[dict] = mapped_column(JSONB)


class IlanDetayi(Base):
    """Açıklamanın son analizi: çıkarılan alanlar ve alıntılı bulgular. Ham metin AciklamaSurumu'nda."""

    __tablename__ = "ilan_detaylari"

    ilan_id: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True)
    metin_ozeti: Mapped[str] = mapped_column(String(64))
    alanlar: Mapped[dict] = mapped_column(JSONB, default=dict)
    kaynak: Mapped[str] = mapped_column(String(60))  # kural | ollama:<model>
    durum: Mapped[str] = mapped_column(String(10))  # bekliyor | tamam | hata
    hata: Mapped[str | None] = mapped_column(Text)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    bulgular: Mapped[list | None] = mapped_column(JSONB)  # bulgular.cikar: alıntılı risk bulguları


class AciklamaSurumu(Base):
    """Bir ilan açıklamasının ham (orijinal) metni ve yapay zekâ özeti; metin değişirse yeni satır açılır."""

    __tablename__ = "aciklama_surumleri"
    __table_args__ = (UniqueConstraint("ilan_id", "metin_ozeti"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ilan_id: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), index=True)
    metin_ozeti: Mapped[str] = mapped_column(String(64))  # ham metnin sha256'sı
    ham_metin: Mapped[str] = mapped_column(Text)
    ai_ozet: Mapped[str | None] = mapped_column(Text)
    ai_ozet_kaynak: Mapped[str | None] = mapped_column(String(100))
    ai_ozet_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ilk_gorulme: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    son_gorulme: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class IlanFotografi(Base):
    """İlan fotoğrafı ve görsel model sonucu. Fotoğrafın kendisi saklanmaz; yalnızca adresi, sınıfı ve okunan bilgi."""

    __tablename__ = "ilan_fotograflari"
    __table_args__ = (UniqueConstraint("ilan_id", "url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ilan_id: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), index=True)
    url: Mapped[str] = mapped_column(Text)
    sira: Mapped[int] = mapped_column(Integer)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)  # sayfada hâlâ var mı
    durum: Mapped[str] = mapped_column(String(10))  # bekliyor | tamam | hata
    sinif: Mapped[str | None] = mapped_column(String(20))  # fotograf.SINIFLAR
    okuma: Mapped[dict | None] = mapped_column(JSONB)  # ekspertiz parçaları ya da tramer kayıtları
    hata: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(String(60))
    surum: Mapped[int] = mapped_column(Integer, default=0)
    ilk_gorulme: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    zaman: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # son analiz


class Degerleme(Base):
    __tablename__ = "degerlemeler"

    ilan_id: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True)
    adil_deger: Mapped[int] = mapped_column(BigInteger)
    alt: Mapped[int] = mapped_column(BigInteger)
    ust: Mapped[int] = mapped_column(BigInteger)
    sapma_yuzde: Mapped[float] = mapped_column(Float)
    orneklem: Mapped[int] = mapped_column(Integer)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AiYaniti(Base):
    __tablename__ = "ai_yanitlari"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ilan_id: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), index=True)
    tur: Mapped[str] = mapped_column(String(30))
    girdi_ozeti: Mapped[str] = mapped_column(String(64))
    icerik: Mapped[dict] = mapped_column(JSONB)
    model: Mapped[str] = mapped_column(String(100))
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class MaliyetAyari(Base):
    """Tek satırlık ayar tablosu: kullanıcının değiştirdiği maliyet varsayımları."""

    __tablename__ = "maliyet_ayarlari"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    degerler: Mapped[dict] = mapped_column(JSONB)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class HasarTercihi(Base):
    """Tek satırlık ayar tablosu: kullanıcının hasar tercihleri (hasar.VARSAYILAN_TERCIH biçiminde)."""

    __tablename__ = "hasar_tercihi"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    degerler: Mapped[dict] = mapped_column(JSONB)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RaporAnalizi(Base):
    """Kullanıcının yapıştırdığı tramer/ekspertiz metninden çıkarılan alanlar (ham metin saklanmaz)."""

    __tablename__ = "rapor_analizleri"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ilan_id: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), index=True)
    tur: Mapped[str] = mapped_column(String(20))
    metin_ozeti: Mapped[str] = mapped_column(String(64))
    alanlar: Mapped[dict] = mapped_column(JSONB)
    kaynak: Mapped[str] = mapped_column(String(100))
    durum: Mapped[str] = mapped_column(String(20))
    hata: Mapped[str | None] = mapped_column(Text)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SistemAnahtari(Base):
    __tablename__ = "sistem_anahtarlari"

    ad: Mapped[str] = mapped_column(String(50), primary_key=True)
    deger: Mapped[str] = mapped_column(Text)


class PushAboneligi(Base):
    __tablename__ = "push_abonelikleri"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    endpoint: Mapped[str] = mapped_column(Text, unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GunlukOzet(Base):
    """Günün kayıtlarından çıkarılan özet; gün başına tek satır."""

    __tablename__ = "gunluk_ozetler"

    tarih: Mapped[date] = mapped_column(Date, primary_key=True)
    veri: Mapped[dict] = mapped_column(JSONB)
    metin: Mapped[str] = mapped_column(Text)
    yorum: Mapped[str | None] = mapped_column(Text)
    yorum_kaynagi: Mapped[str | None] = mapped_column(String(100))
    gonderildi: Mapped[bool] = mapped_column(Boolean, default=False)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Arac(Base):
    """Aynı fiziksel aracı temsil eder; yeniden yayınlanan ya da iki sitedeki ilanlar buna bağlanır."""

    __tablename__ = "araclar"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AracAyrimi(Base):
    """Kullanıcının "aynı araç değil" dediği ilan çifti (ilan_a < ilan_b); bir daha otomatik birleşmez."""

    __tablename__ = "arac_ayrimlari"

    ilan_a: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True)
    ilan_b: Mapped[int] = mapped_column(ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True)
    zaman: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TaramaIsi(Base):
    """Otomatik ya da elle başlatılan bir tarama (bir arama + bir site) ya da site oturumu açma işi."""

    __tablename__ = "tarama_isleri"
    __table_args__ = (Index("ix_tarama_isleri_site_durum", "site", "durum"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    arama_id: Mapped[int | None] = mapped_column(ForeignKey("aramalar.id", ondelete="CASCADE"), index=True)
    site: Mapped[str] = mapped_column(String(20))
    mod: Mapped[str] = mapped_column(String(10))  # hizli | detayli | eksik | giris
    tetikleyen: Mapped[str] = mapped_column(String(10))  # program | elle | kacan
    # bekliyor | calisiyor | kullanici_bekleniyor | bitti | hata | atlandi | iptal
    durum: Mapped[str] = mapped_column(String(25), default="bekliyor")
    sebep: Mapped[str | None] = mapped_column(Text)
    ilerleme: Mapped[str | None] = mapped_column(String(200))
    devam_istendi: Mapped[bool] = mapped_column(Boolean, default=False)
    iptal_istendi: Mapped[bool] = mapped_column(Boolean, default=False)
    planlanan: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    baslangic: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    bitis: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sayfa_sayisi: Mapped[int] = mapped_column(Integer, default=0)
    ilan_okunan: Mapped[int] = mapped_column(Integer, default=0)
    yeni: Mapped[int] = mapped_column(Integer, default=0)
    fiyat_degisen: Mapped[int] = mapped_column(Integer, default=0)
    detay_acilan: Mapped[int] = mapped_column(Integer, default=0)
    analiz_edilen: Mapped[int] = mapped_column(Integer, default=0)
    aciklama_okunamayan: Mapped[int] = mapped_column(Integer, default=0)
