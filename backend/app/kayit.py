"""Eklentinin gönderdiği bir sonuç sayfasını işler: ayrıştırır, sağlık kontrolü yapar, ilanları
ve fiyat geçmişini günceller, aramayla eşleştirir."""

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import arac
from app.config import ayarlar
from app.filtreler import AramaFiltreleri, IlanVerisi, filtre_disi_nedenleri
from app.kaynaklar import arabam, sahibinden
from app.kaynaklar.ortak import SayfaSonucu, YapiDegisti
from app.models import Arama, AramaIlan, FiyatGoruntusu, Ilan, MarkaModelAgaci, Yakalama
from app.normalize import anahtar

AYRISTIRICILAR = {"arabam": arabam.ayristir, "sahibinden": sahibinden.ayristir}
EKSIK_ORANI_SINIRI = 0.2
AGAC_YENILEME = timedelta(hours=24)


@dataclass
class YakalamaSonucu:
    yakalama: Yakalama
    yeni_ilanlar: list[Ilan] = field(default_factory=list)
    dusenler: list[tuple[Ilan, int, int]] = field(default_factory=list)
    # (yeni ilan, aynı aracın önceki ilanı): yeniden yayınlanan ya da diğer sitede zaten olan araçlar
    tekrar: list[tuple[Ilan, Ilan]] = field(default_factory=list)
    ilk_kayit: bool = False


def _hata_kaydet(kaynak: str, veri: dict, simdi: datetime) -> None:
    dizin = Path(ayarlar.hata_dizini)
    dizin.mkdir(parents=True, exist_ok=True)
    ad = f"{simdi.strftime('%Y%m%d-%H%M%S-%f')}_{kaynak}.json"
    (dizin / ad).write_text(json.dumps(veri, ensure_ascii=False, default=str), encoding="utf-8")
    sinir = simdi - timedelta(days=14)
    for eski in dizin.glob("*.json"):
        if datetime.fromtimestamp(eski.stat().st_mtime, tz=timezone.utc) < sinir:
            eski.unlink(missing_ok=True)


def _saglik_hatasi(s: SayfaSonucu) -> str | None:
    if s.site_toplam and s.site_toplam > 0 and not s.ilanlar and not s.atlanan:
        return f"Sayfa {s.site_toplam} sonuç olduğunu söylüyor ama hiç ilan okunamadı"
    toplam = len(s.ilanlar) + s.eksik_alanli
    if toplam and s.eksik_alanli / toplam > EKSIK_ORANI_SINIRI:
        return f"İlanların {s.eksik_alanli}/{toplam} tanesinde fiyat, km ya da yıl okunamadı"
    return None


def _alanlari_yaz(ilan: Ilan, v: IlanVerisi) -> None:
    for ad in ("url", "model_adi", "marka", "model", "seri", "yil", "km", "yakit", "vites",
               "kasa", "renk", "il", "ilce", "satici_tipi", "resim_url", "ilan_tarihi"):
        deger = getattr(v, ad)
        if deger is not None:
            setattr(ilan, ad, deger)
    ilan.marka_anahtar = anahtar(ilan.marka) or None
    ilan.model_anahtar = anahtar(ilan.model) or None


def _agac_guncelle(session: Session, facets: list, simdi: datetime) -> None:
    ozet = arabam.markalari_ozetle(facets)
    if not ozet["markalar"]:
        return
    kayit = session.get(MarkaModelAgaci, "arabam")
    if kayit is None:
        session.add(MarkaModelAgaci(kaynak="arabam", guncelleme=simdi, agac=ozet))
    elif simdi - kayit.guncelleme > AGAC_YENILEME:
        kayit.agac, kayit.guncelleme = ozet, simdi


def yakalama_isle(
    session: Session,
    arama: Arama,
    kaynak: str,
    sayfa_url: str,
    veri: dict,
    simdi: datetime | None = None,
) -> YakalamaSonucu:
    simdi = simdi or datetime.now(timezone.utc)
    if kaynak not in AYRISTIRICILAR:
        raise ValueError(f"bilinmeyen kaynak: {kaynak}")
    onceki_basarili = session.scalar(
        select(Yakalama.id).where(Yakalama.arama_id == arama.id, Yakalama.durum == "tamam").limit(1)
    )
    yakalama = Yakalama(arama_id=arama.id, kaynak=kaynak, sayfa_url=sayfa_url, zaman=simdi,
                        okunan=0, yeni=0, fiyat_degisen=0, filtre_disi=0, atlanan=0, durum="tamam")
    session.add(yakalama)
    sonuc = YakalamaSonucu(yakalama=yakalama, ilk_kayit=onceki_basarili is None)

    try:
        sayfa = AYRISTIRICILAR[kaynak]({**veri, "sayfa_url": sayfa_url})
        hata = _saglik_hatasi(sayfa)
    except YapiDegisti as e:
        sayfa, hata = None, str(e)

    if sayfa is not None:
        yakalama.sayfa_no = sayfa.sayfa_no
        yakalama.site_toplam = sayfa.site_toplam
        yakalama.site_toplam_sayfa = sayfa.site_toplam_sayfa
        yakalama.atlanan = sayfa.atlanan
    if hata:
        yakalama.durum, yakalama.hata_turu, yakalama.hata_mesaji = "hata", "yapi_degisti", hata
        _hata_kaydet(kaynak, veri, simdi)
        session.flush()
        return sonuc

    session.flush()
    filtre = AramaFiltreleri.model_validate(arama.filtreler or {})
    for v in sayfa.ilanlar:
        yakalama.okunan += 1
        dusus: tuple[Ilan, int, int] | None = None
        onceki: Ilan | None = None
        ilan = session.scalar(
            select(Ilan).where(Ilan.kaynak == v.kaynak, Ilan.kaynak_ilan_no == v.kaynak_ilan_no)
        )
        if ilan is None:
            ilan = Ilan(kaynak=v.kaynak, kaynak_ilan_no=v.kaynak_ilan_no, ilk_gorulme=simdi,
                        son_gorulme=simdi, son_fiyat=v.fiyat, takip=False, ilgilenmiyorum=False)
            _alanlari_yaz(ilan, v)
            session.add(ilan)
            session.flush()
            session.add(FiyatGoruntusu(ilan_id=ilan.id, zaman=simdi, fiyat=v.fiyat))
            onceki = arac.eslestir(session, ilan, simdi)
            if onceki is not None:
                grup = arac.kardesler(session, ilan)
                ilan.takip = any(i.takip for i in grup)
                ilan.ilgilenmiyorum = any(i.ilgilenmiyorum for i in grup)
                if v.fiyat < onceki.son_fiyat:
                    dusus = (ilan, onceki.son_fiyat, v.fiyat)
        else:
            _alanlari_yaz(ilan, v)
            ilan.son_gorulme = max(ilan.son_gorulme, simdi)
            if v.fiyat != ilan.son_fiyat:
                eski = ilan.son_fiyat
                ilan.son_fiyat = v.fiyat
                session.add(FiyatGoruntusu(ilan_id=ilan.id, zaman=simdi, fiyat=v.fiyat))
                yakalama.fiyat_degisen += 1
                if v.fiyat < eski:
                    dusus = (ilan, eski, v.fiyat)

        filtre_ici = not filtre_disi_nedenleri(v, filtre)
        if filtre_ici and dusus:
            sonuc.dusenler.append(dusus)
        if not filtre_ici:
            yakalama.filtre_disi += 1
        bag = session.get(AramaIlan, (arama.id, ilan.id))
        if bag is None:
            session.add(AramaIlan(arama_id=arama.id, ilan_id=ilan.id, ilk_eslesme=simdi, filtre_ici=filtre_ici))
            if filtre_ici and onceki is not None:
                if dusus is None:
                    sonuc.tekrar.append((ilan, onceki))
            elif filtre_ici:
                yakalama.yeni += 1
                sonuc.yeni_ilanlar.append(ilan)
        else:
            bag.filtre_ici = filtre_ici

    if kaynak == "arabam" and veri.get("facets"):
        _agac_guncelle(session, veri["facets"], simdi)
    session.flush()
    return sonuc
