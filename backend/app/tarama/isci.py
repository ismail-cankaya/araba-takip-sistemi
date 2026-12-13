"""Bir tarama işini baştan sona yürütür: sonuç sayfalarını gezer, kaydeder, detaylı modda açıklamaları
analiz eder. Tarayıcı `Tarayici` protokolünün arkasındadır; testlerde sahte tarayıcı kullanılır.

Kurallar: doğrulama düğmesine basılmaz, gizlenilmez; engel çıkarsa beklenir ve kullanıcıya haber verilir.
Şifre log'a, veritabanına, hata kaydına yazılmaz; giriş sayfası hiçbir zaman hata kaydı olarak saklanmaz."""

import logging
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import aciklama, bildirim, hasar
from app.config import ayarlar
from app.kayit import kayit_sonrasi, sonuclari_birlestir, yakalama_isle
from app.models import Arama, Ilan, TaramaIsi
from app.tarama import sira
from app.tarama.ayarlar import AramaTaramaAyarlari, GenelTaramaAyarlari, etkin_ayarlar, oturum_oku, oturum_yaz
from app.tarama.sayfalar import aciklama_bul, sayfa_turu, sayfa_url
from app.tarama.secim import detay_adaylari

log = logging.getLogger(__name__)

SAHIBINDEN_ANA = "https://www.sahibinden.com/"
OKUYUCULAR = {"arabam": "arabamOku", "sahibinden": "sahibindenOku"}
DOGRULAMA_BEKLEME = 30  # sn: "kontrol ediliyor" ekranının kendiliğinden geçmesi için
YOKLAMA = 5  # sn
GIRIS_ARALIGI = timedelta(hours=6)
MAKS_ENGEL = 5
OKUNAMAYAN_ORANI = 0.3
OKUNAMAYAN_EN_AZ = 5


@dataclass
class SayfaBilgisi:
    url: str
    baslik: str
    metin_basi: str
    html: str


class Tarayici(Protocol):
    def ac(self, site: str) -> None: ...
    def kapat(self) -> None: ...
    def git(self, url: str) -> SayfaBilgisi: ...
    def oku(self, js_fonksiyon_adi: str) -> dict: ...
    def yenile(self) -> SayfaBilgisi: ...
    def giris_doldur(self, eposta: str, sifre: str) -> SayfaBilgisi: ...


@dataclass
class Ortam:
    session: Session
    tarayici: Tarayici
    bekle: Callable[[float], None]
    simdi: Callable[[], datetime]
    eposta: str | None
    sifre: str | None
    rastgele: Callable[[float, float], float] = random.uniform


class _Durdur(Exception):
    def __init__(self, durum: str, sebep: str | None, bildir: bool = False):
        super().__init__(sebep)
        self.durum, self.sebep, self.bildir = durum, sebep, bildir


@dataclass
class _Is:
    """Bir işin yürütme durumu."""
    o: Ortam
    is_: TaramaIsi
    genel: GenelTaramaAyarlari
    acik: bool = False
    ek_sebep: list[str] = field(default_factory=list)

    @property
    def s(self) -> Session:
        return self.o.session

    @property
    def site(self) -> str:
        return self.is_.site

    def tarayici(self) -> Tarayici:
        if not self.acik:
            self.o.tarayici.ac(self.site)
            self.acik = True
        return self.o.tarayici

    def iptal_kontrol(self) -> None:
        self.s.refresh(self.is_)
        if self.is_.iptal_istendi:
            raise _Durdur("iptal", "Kullanıcı iptal etti")

    def kaydet(self, **alanlar) -> None:
        for k, v in alanlar.items():
            setattr(self.is_, k, v)
        self.s.commit()


def giris_denenebilir_mi(oturum: dict, simdi: datetime) -> bool:
    if oturum.get("basarisiz"):
        return False
    son = oturum.get("son_deneme")
    return not son or simdi - datetime.fromisoformat(son) >= GIRIS_ARALIGI


def isi_calistir(ortam: Ortam, is_id: int) -> None:
    s = ortam.session
    is_ = s.get(TaramaIsi, is_id)
    s.commit()
    arama = s.get(Arama, is_.arama_id) if is_.arama_id else None
    c = _Is(o=ortam, is_=is_, genel=etkin_ayarlar(s, arama))
    try:
        if is_.mod == "giris":
            _git_engelsiz(c, SAHIBINDEN_ANA, hedef=None)
            sira.bitir(s, is_, "bitti", ortam.simdi())
        else:
            if arama is None:
                raise _Durdur("hata", "Arama silinmiş")
            _tarama(c, arama)
    except _Durdur as d:
        if d.durum == "hata":
            s.rollback()
        is_ = s.get(TaramaIsi, is_id)
        sira.bitir(s, is_, d.durum, ortam.simdi(), d.sebep)
        if d.bildir:
            _hata_bildir(arama, is_)
    except Exception as e:  # işçi çökmesin; iş hata olarak kapanır
        log.exception("tarama işi %s hata verdi", is_id)
        s.rollback()
        is_ = s.get(TaramaIsi, is_id)
        sira.bitir(s, is_, "hata", ortam.simdi(), f"{type(e).__name__}: {e}"[:300])
        _hata_bildir(arama, is_)
    finally:
        if c.acik:
            try:
                ortam.tarayici.kapat()
            except Exception:
                log.warning("tarayıcı kapatılamadı", exc_info=True)
        s.commit()


def _hata_bildir(arama: Arama | None, is_: TaramaIsi) -> None:
    ad = arama.ad if arama else "sahibinden girişi"
    bildirim.gonder(f"{ad} · {sira.SITE_ADI.get(is_.site, is_.site)} taraması: {is_.sebep}")


def _tarama(c: _Is, arama: Arama) -> None:
    from app.api.aramalar import arabam_linkleri

    s, is_, site = c.s, c.is_, c.site
    ta = AramaTaramaAyarlari.model_validate(arama.tarama_ayarlari or {})
    linkler = arabam_linkleri(s, arama) if site == "arabam" else list((arama.linkler or {}).get("sahibinden") or [])
    if not linkler:
        raise _Durdur("atlandi", f"Bu arama için {sira.SITE_ADI[site]} linki yok")
    baslangic = is_.baslangic or c.o.simdi()
    sonuclar = []
    sinir_doldu = False
    for link in linkler:
        for n in range(1, ta.azami_sayfa + 1):
            kullanilan, _ = sira.bugun_kullanilan(s, site, c.o.simdi(), ayarlar.saat_dilimi)
            if kullanilan >= c.genel.gunluk_sayfa:
                if not sonuclar:
                    raise _Durdur("atlandi", "Günlük sayfa sınırı doldu", bildir=True)
                sinir_doldu = True
                break
            if sonuclar:
                c.o.bekle(c.o.rastgele(*c.genel.sayfa_bekleme))
            c.iptal_kontrol()
            sayfa, tur = _git_engelsiz(c, sayfa_url(site, link, n), hedef=("liste",))
            if tur != "liste":
                raise _Durdur("hata", "Sayfa tanınmadı: sonuç listesi bulunamadı", bildir=True)
            okunan = c.tarayici().oku(OKUYUCULAR[site])
            if okunan.get("hata") or "veri" not in okunan:
                raise _Durdur("hata", f"Sayfa okunamadı: {okunan.get('hata') or 'veri yok'}", bildir=True)
            sonuc = yakalama_isle(s, arama, site, sayfa.url, okunan["veri"], simdi=baslangic)
            y = sonuc.yakalama
            c.kaydet(sayfa_sayisi=is_.sayfa_sayisi + 1, ilan_okunan=is_.ilan_okunan + y.okunan,
                     yeni=is_.yeni + y.yeni, fiyat_degisen=is_.fiyat_degisen + y.fiyat_degisen,
                     ilerleme=f"sayfa {n}/{ta.azami_sayfa}")
            if y.durum != "tamam":
                raise _Durdur("hata", y.hata_mesaji or "Sayfa yapısı değişmiş olabilir", bildir=True)
            sonuclar.append(sonuc)
            if ((ta.erken_dur and y.yeni == 0 and y.fiyat_degisen == 0) or y.okunan == 0
                    or (y.site_toplam_sayfa and n >= y.site_toplam_sayfa)):
                break
        if sinir_doldu:
            break
    birlesik = sonuclari_birlestir(sonuclar)
    metin = kayit_sonrasi(s, arama, birlesik)
    s.commit()
    if sinir_doldu:
        c.ek_sebep.append("Günlük sayfa sınırı doldu")
    if is_.mod == "detayli" and ta.azami_detay > 0:
        _detaylar(c, arama, birlesik, ta, baslangic)
    sebep = "; ".join(c.ek_sebep) or None
    sira.bitir(s, is_, "bitti", c.o.simdi(), sebep)
    s.commit()
    ozet = bildirim.tarama_ozeti_metni(arama, metin, is_)
    if ozet and arama.bildirim:
        bildirim.kayit_bildirimi_gonder(ozet)
    if any("okunamadı" in x for x in c.ek_sebep):
        bildirim.gonder(f"{arama.ad} · {sira.SITE_ADI[c.site]} taraması: {sebep}")


def _detaylar(c: _Is, arama: Arama, birlesik, ta: AramaTaramaAyarlari, baslangic: datetime) -> None:
    s, is_, site = c.s, c.is_, c.site
    gorulen = list(s.scalars(select(Ilan.id).where(Ilan.kaynak == site, Ilan.son_gorulme == baslangic)))
    adaylar = [(i.id, i.url) for i in detay_adaylari(s, birlesik, gorulen, ta.detay_secimi, ta.azami_detay)]
    for k, (ilan_id, url) in enumerate(adaylar, 1):
        _, kullanilan = sira.bugun_kullanilan(s, site, c.o.simdi(), ayarlar.saat_dilimi)
        if kullanilan >= c.genel.gunluk_detay:
            c.ek_sebep.append("Günlük detay sınırı doldu")
            break
        c.o.bekle(c.o.rastgele(*c.genel.detay_bekleme))
        c.iptal_kontrol()
        sayfa, _tur = _git_engelsiz(c, url, hedef=("detay",))
        metin = aciklama_bul(site, sayfa.html)
        site_hasar = hasar.hasar_bul(site, sayfa.html)
        if site_hasar is not None:
            hasar.site_kaydet(s, s.get(Ilan, ilan_id), site_hasar, c.o.simdi())
        okunamayan, analiz = is_.aciklama_okunamayan, is_.analiz_edilen
        if metin is None:
            okunamayan += 1
        else:
            d = aciklama.analiz_et(s, s.get(Ilan, ilan_id), metin)
            if d.durum == "tamam":
                analiz += 1
        c.kaydet(detay_acilan=is_.detay_acilan + 1, aciklama_okunamayan=okunamayan, analiz_edilen=analiz,
                 ilerleme=f"detay {k}/{len(adaylar)}")
    if is_.detay_acilan >= OKUNAMAYAN_EN_AZ and is_.aciklama_okunamayan / is_.detay_acilan > OKUNAMAYAN_ORANI:
        c.ek_sebep.append(f"Açıklamaların çoğu okunamadı ({is_.aciklama_okunamayan}/{is_.detay_acilan}): "
                          "sayfa yapısı değişmiş olabilir")


def _git_engelsiz(c: _Is, url: str, hedef: tuple[str, ...] | None) -> tuple[SayfaBilgisi, str]:
    """Adrese gider; doğrulama ya da giriş çıkarsa bekler / giriş yapar / kullanıcıyı bekler.
    `hedef` verilmişse engelden sonra sayfa hedef türde değilse adrese yeniden gidilir."""
    sayfa = c.tarayici().git(url)
    engel_gecildi = False
    for _ in range(MAKS_ENGEL):
        tur = _tur(c, sayfa)
        if tur == "dogrulama":
            sayfa = _dogrulama_bekle(c, sayfa)
            engel_gecildi = True
            continue
        if tur == "giris":
            sayfa = _giris_gec(c)
            engel_gecildi = True
            continue
        if engel_gecildi and hedef and tur not in hedef:
            sayfa = c.tarayici().git(url)
            engel_gecildi = False
            continue
        return sayfa, tur
    raise _Durdur("hata", "Engel aşılamadı: sayfa açılamadı", bildir=True)


def _tur(c: _Is, sayfa: SayfaBilgisi) -> str:
    return sayfa_turu(c.site, sayfa.url, sayfa.baslik, sayfa.metin_basi, sayfa.html)


def _dogrulama_bekle(c: _Is, sayfa: SayfaBilgisi) -> SayfaBilgisi:
    for _ in range(DOGRULAMA_BEKLEME // YOKLAMA):
        c.o.bekle(YOKLAMA)
        sayfa = c.tarayici().yenile()
        if _tur(c, sayfa) != "dogrulama":
            return sayfa
    return _kullanici_bekle(c, f"{sira.SITE_ADI[c.site]} doğrulama ekranı gösteriyor")


def _giris_gec(c: _Is) -> SayfaBilgisi:
    simdi = c.o.simdi()
    if (c.site == "sahibinden" and c.o.eposta and c.o.sifre
            and giris_denenebilir_mi(oturum_oku(c.s, c.site), simdi)):
        oturum_yaz(c.s, c.site, son_deneme=simdi.isoformat())
        c.s.commit()
        sayfa = c.tarayici().giris_doldur(c.o.eposta, c.o.sifre)
        if _tur(c, sayfa) != "giris":
            oturum_yaz(c.s, c.site, son_giris=simdi.isoformat(), basarisiz=False)
            c.s.commit()
            return sayfa
        oturum_yaz(c.s, c.site, basarisiz=True)
        c.s.commit()
        sebep = "sahibinden otomatik giriş başarısız (doğrulama kodu, CAPTCHA ya da hatalı bilgi olabilir)"
    else:
        sebep = "sahibinden giriş istiyor"
    sayfa = _kullanici_bekle(c, sebep)
    if _tur(c, sayfa) != "giris":
        oturum_yaz(c.s, c.site, son_giris=c.o.simdi().isoformat(), basarisiz=False)
        c.s.commit()
    return sayfa


def _kullanici_bekle(c: _Is, sebep: str) -> SayfaBilgisi:
    oturum_yaz(c.s, c.site, giris_istendi=c.o.simdi().isoformat())
    c.kaydet(durum="kullanici_bekleniyor", sebep=sebep, devam_istendi=False)
    bildirim.gonder(bildirim.kullanici_bekleniyor_metni(c.site, sebep))
    gecen = 0
    while gecen < c.genel.kullanici_bekleme_dk * 60:
        c.o.bekle(YOKLAMA)
        gecen += YOKLAMA
        c.iptal_kontrol()
        if c.is_.devam_istendi:
            c.kaydet(durum="calisiyor", sebep=None, devam_istendi=False)
            return c.tarayici().yenile()
    raise _Durdur("atlandi", "Kullanıcı beklendi, süre doldu")
