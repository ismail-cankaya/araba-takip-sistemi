import json
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_session
from app import ai, arac, hasar, ozet, pazarlik, rapor, risk, sorular, tercih
from app import aciklama as aciklama_mod
from app import fotograf
from app import degerleme as dg
from app.config import ayarlar
from app.models import (AiYaniti, Arama, AramaIlan, Degerleme, FiyatGoruntusu, Ilan, IlanDetayi,
                        RaporAnalizi)
from app.semalar import (
    AciklamaBilgi, AracIlani, AramaKisa, DegerlemeBilgi, DegerlemeYetersiz, FiyatNoktasi, IlanDetay, IlanGuncelle, IlanListesi, IlanOzet,
    SoruListesi,
)

router = APIRouter(prefix="/api/ilanlar", tags=["ilanlar"])

YENI_SURESI = timedelta(hours=48)
Siralama = Literal["yeni", "fiyat_artan", "fiyat_azalan", "km", "yil", "dusus", "firsat", "kisisel"]
Durum = Literal["yeni", "dusen", "firsat"]
_TR_HARF, _TR_SADE = "çÇğĞıIİöÖşŞüÜ", "ccggiiioossuu"


def durum_kosulu(durum: Durum, ilk, simdi: datetime):
    """İlan listesi ve ana sayfa için ortak durum koşulu. `ilk`: `_ilk_fiyatlar()` alt sorgusu."""
    if durum == "yeni":
        return Ilan.ilk_gorulme >= simdi - YENI_SURESI
    if durum == "dusen":
        return Ilan.son_fiyat < ilk.c.ilk_fiyat
    return Degerleme.sapma_yuzde <= ozet.FIRSAT_SINIRI


def _sade(ifade):
    return func.lower(func.translate(ifade, _TR_HARF, _TR_SADE))


def metin_kosulu(q: str):
    """Model adı, il, ilçe içinde geçen metin (Türkçe harf ve büyük/küçük duyarsız) ya da ilan no."""
    q = q.strip()
    sade = q.translate(str.maketrans(_TR_HARF, _TR_SADE)).lower()
    desen = "%" + sade.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"  # % ve _ harfiyen aranır
    return or_(_sade(Ilan.model_adi).like(desen, escape="\\"), _sade(func.coalesce(Ilan.il, "")).like(desen, escape="\\"),
               _sade(func.coalesce(Ilan.ilce, "")).like(desen, escape="\\"), Ilan.kaynak_ilan_no == q)


def _ilk_fiyatlar():
    """İlan başına ilk görülen fiyat."""
    sirali = select(
        FiyatGoruntusu.ilan_id,
        FiyatGoruntusu.fiyat,
        func.row_number().over(
            partition_by=FiyatGoruntusu.ilan_id, order_by=(FiyatGoruntusu.zaman, FiyatGoruntusu.id)
        ).label("sira"),
    ).subquery()
    return select(sirali.c.ilan_id, sirali.c.fiyat.label("ilk_fiyat")).where(sirali.c.sira == 1).subquery()


def _ozet_alanlari(ilan: Ilan, simdi: datetime, d: Degerleme | None) -> dict:
    fiyatlar = [f.fiyat for f in ilan.fiyatlar]
    ilk = fiyatlar[0] if fiyatlar else ilan.son_fiyat
    onceki = fiyatlar[-2] if len(fiyatlar) > 1 else None
    return dict(
        id=ilan.id, kaynak=ilan.kaynak, kaynak_ilan_no=ilan.kaynak_ilan_no, url=ilan.url,
        model_adi=ilan.model_adi, marka=ilan.marka, model=ilan.model, seri=ilan.seri, yil=ilan.yil,
        km=ilan.km, yakit=ilan.yakit, vites=ilan.vites, renk=ilan.renk, son_fiyat=ilan.son_fiyat,
        ilk_fiyat=ilk, onceki_fiyat=onceki,
        dusus_yuzde=round((ilk - ilan.son_fiyat) / ilk * 100, 1) if ilk and ilk != ilan.son_fiyat else None,
        il=ilan.il, ilce=ilan.ilce, satici_tipi=ilan.satici_tipi, resim_url=ilan.resim_url,
        ilan_tarihi=ilan.ilan_tarihi, ilk_gorulme=ilan.ilk_gorulme, son_gorulme=ilan.son_gorulme,
        gun=(simdi - ilan.ilk_gorulme).days, yeni=simdi - ilan.ilk_gorulme < YENI_SURESI,
        takip=ilan.takip, ilgilenmiyorum=ilan.ilgilenmiyorum,
        ilgilenmeme_nedeni=ilan.ilgilenmeme_nedeni, satildi=ilan.satildi,
        adil_deger=d.adil_deger if d else None, sapma_yuzde=d.sapma_yuzde if d else None,
        hasar=risk.etkin_hasar(ilan), detay_eksik=ilan.detay_zamani is None,
        risk_rozetleri=risk.rozetler(ilan.risk), risk_sinifi=risk.sinif(ilan.risk, ilan.hasar),
    )


@router.get("", response_model=IlanListesi)
def listele(
    arama_id: int | None = None,
    siralama: Siralama = "yeni",
    kaynak: str | None = None,
    sadece_takip: bool = False,
    ilgilenmiyorum_gizle: bool = True,
    durum: Durum | None = None,
    q: str | None = None,
    hasar_gizle: bool = True,
    marka_anahtar: str | None = None,
    model_anahtar: str | None = None,
    yil: int | None = None,
    sayfa: int = 1,
    adet: int = 50,
    session: Session = Depends(get_session),
):
    ilk = _ilk_fiyatlar()
    sorgu = (select(Ilan, Degerleme).join(ilk, ilk.c.ilan_id == Ilan.id)
             .outerjoin(Degerleme, Degerleme.ilan_id == Ilan.id))
    if arama_id is not None:
        sorgu = sorgu.join(AramaIlan, AramaIlan.ilan_id == Ilan.id).where(
            AramaIlan.arama_id == arama_id, AramaIlan.filtre_ici.is_(True))
    if kaynak:
        sorgu = sorgu.where(Ilan.kaynak == kaynak)
    if sadece_takip:
        sorgu = sorgu.where(Ilan.takip.is_(True))
    if ilgilenmiyorum_gizle:
        sorgu = sorgu.where(Ilan.ilgilenmiyorum.is_(False))
    if durum:
        sorgu = sorgu.where(durum_kosulu(durum, ilk, datetime.now(timezone.utc)))
    if q and q.strip():
        sorgu = sorgu.where(metin_kosulu(q))
    if marka_anahtar:
        sorgu = sorgu.where(Ilan.marka_anahtar == marka_anahtar)
    if model_anahtar:
        sorgu = sorgu.where(Ilan.model_anahtar == model_anahtar)
    if yil is not None:
        sorgu = sorgu.where(Ilan.yil == yil)
    hasar_tercihi = hasar.tercih_getir(session)
    gizli = hasar.gizli_idler(session, hasar_tercihi) if hasar_gizle else set()
    gizlenen = 0
    if gizli:
        gizlenen = session.scalar(select(func.count()).select_from(sorgu.where(Ilan.id.in_(gizli)).subquery())) or 0
        sorgu = sorgu.where(Ilan.id.notin_(gizli))

    toplam = session.scalar(select(func.count()).select_from(sorgu.subquery()))
    dusus = (ilk.c.ilk_fiyat - Ilan.son_fiyat) * 1.0 / ilk.c.ilk_fiyat
    sira = {
        "yeni": [Ilan.ilk_gorulme.desc(), Ilan.id.desc()],
        "fiyat_artan": [Ilan.son_fiyat.asc(), Ilan.id],
        "fiyat_azalan": [Ilan.son_fiyat.desc(), Ilan.id],
        "km": [Ilan.km.asc().nulls_last(), Ilan.id],
        "yil": [Ilan.yil.desc().nulls_last(), Ilan.id],
        "dusus": [dusus.desc(), Ilan.id],
        "firsat": [Degerleme.sapma_yuzde.asc().nulls_last(), Ilan.id],
        "kisisel": [Ilan.id],
    }[siralama]
    adet = max(1, min(adet, 200))
    kurallar, model = tercih.ogren(session), tercih.puan_modeli(session)

    def kisisel(i: Ilan, d: Degerleme | None) -> int | None:
        return model.puan(i, d.sapma_yuzde if d else None) if model else None

    if siralama == "kisisel":  # puan veritabanında değil: hepsini puanla, sırala, sonra sayfala
        hepsi = session.execute(sorgu.options(selectinload(Ilan.fiyatlar)).order_by(*sira)).all()
        hepsi.sort(key=lambda t: -(kisisel(*t) if model else 0))
        satirlar = hepsi[(max(sayfa, 1) - 1) * adet:][:adet]
    else:
        satirlar = session.execute(
            sorgu.options(selectinload(Ilan.fiyatlar)).order_by(*sira).offset((max(sayfa, 1) - 1) * adet).limit(adet)
        ).all()
    return IlanListesi(toplam=toplam or 0, ogeler=ozetle(session, satirlar, kurallar, kisisel, hasar_tercihi),
                       hasar_gizlenen=gizlenen)


def ozetle(session: Session, satirlar, kurallar=None, kisisel=None, hasar_tercihi=None) -> list[IlanOzet]:
    """(Ilan, Degerleme) satırlarını liste öğelerine çevirir (aynı araç sayısı, tercih uyumu dahil)."""
    if kurallar is None:
        kurallar = tercih.ogren(session)
    if hasar_tercihi is None:
        hasar_tercihi = hasar.tercih_getir(session)
    detaylar = {x.ilan_id: x.alanlar for x in session.scalars(select(IlanDetayi).where(
        IlanDetayi.ilan_id.in_([i.id for i, _ in satirlar])))}
    simdi = datetime.now(timezone.utc)
    arac_idleri = {i.arac_id for i, _ in satirlar if i.arac_id is not None}
    sayilar = dict(session.execute(select(Ilan.arac_id, func.count()).where(
        Ilan.arac_id.in_(arac_idleri)).group_by(Ilan.arac_id)).all()) if arac_idleri else {}
    return [
        IlanOzet(**_ozet_alanlari(i, simdi, d), arac_ilan_sayisi=sayilar.get(i.arac_id, 1),
                 kisisel_puan=kisisel(i, d) if kisisel else None,
                 uymayan=tercih.uymayanlar(i, kurallar, d.sapma_yuzde if d else None, detaylar.get(i.id)),
                 hasar_ihlal=hasar.ihlaller(risk.etkin_hasar(i), hasar_tercihi))
        for i, d in satirlar]


def _detay(session: Session, ilan: Ilan) -> IlanDetay:
    aramalar = session.execute(
        select(Arama.id, Arama.ad).join(AramaIlan, AramaIlan.arama_id == Arama.id)
        .where(AramaIlan.ilan_id == ilan.id).order_by(Arama.id)
    ).all()
    d = session.get(Degerleme, ilan.id)
    yetersiz = None
    if d is None:
        yetersiz = DegerlemeYetersiz(
            orneklem=dg.grup_ornek_sayisi(session, ilan.marka_anahtar, ilan.model_anahtar),
            gereken=ayarlar.degerleme_min_ornek)
    simdi = datetime.now(timezone.utc)
    g = arac.gecmis(session, ilan)
    kaynaklar = {i.id: i.kaynak for i in arac.uyeler(session, ilan)}
    kardesler = arac.kardesler(session, ilan)
    return IlanDetay(
        **_ozet_alanlari(ilan, simdi, d),
        arac_ilan_sayisi=g.ilan_sayisi,
        hasar_ihlal=hasar.ihlaller(risk.etkin_hasar(ilan), hasar.tercih_getir(session)),
        ayni_arac=[AracIlani.model_validate(i, from_attributes=True) for i in kardesler],
        olasi_ayni=[AracIlani.model_validate(i, from_attributes=True) for i in arac.olasi(session, ilan)],
        arac_gun=(simdi - g.ilk_gorulme).days,
        degerleme=DegerlemeBilgi(adil_deger=d.adil_deger, alt=d.alt, ust=d.ust, sapma_yuzde=d.sapma_yuzde,
                                 orneklem=d.orneklem, uyari=dg.uyari(d)) if d else None,
        degerleme_yetersiz=yetersiz,
        aciklama=AciklamaBilgi(**a) if (a := aciklama_mod.aciklama_bilgisi(session, ilan.id)) else None,
        fotograflar=fotograf.ozet(session, ilan.id),
        risk=ilan.risk,
        notu=ilan.notu,
        fiyat_gecmisi=[FiyatNoktasi(zaman=f.zaman, fiyat=f.fiyat, ilan_id=f.ilan_id, kaynak=kaynaklar.get(f.ilan_id))
                       for f in g.fiyatlar],
        aramalar=[AramaKisa(id=i, ad=ad) for i, ad in aramalar],
    )


def _getir(session: Session, ilan_id: int) -> Ilan:
    ilan = session.get(Ilan, ilan_id)
    if ilan is None:
        raise HTTPException(404, "İlan bulunamadı")
    return ilan


@router.get("/{ilan_id}", response_model=IlanDetay)
def getir(ilan_id: int, session: Session = Depends(get_session)):
    return _detay(session, _getir(session, ilan_id))


@router.patch("/{ilan_id}", response_model=IlanDetay)
def guncelle(ilan_id: int, girdi: IlanGuncelle, session: Session = Depends(get_session)):
    ilan = _getir(session, ilan_id)
    degerler = girdi.model_dump(exclude_unset=True)
    for ad, deger in degerler.items():
        setattr(ilan, ad, deger)
    if degerler.get("ilgilenmiyorum") is False:
        ilan.ilgilenmeme_nedeni = None
    if ilan.ilgilenmeme_nedeni == "satilmis":
        ilan.satildi = True
    if ilan.ilgilenmeme_nedeni:
        ilan.ilgilenmiyorum = True
    session.commit()
    return _detay(session, ilan)


def _soru_girdisi(session: Session, ilan: Ilan, simdi: datetime):
    detay = session.get(IlanDetayi, ilan.id)
    d = session.get(Degerleme, ilan.id)
    alanlar = detay.alanlar if detay else None
    g = arac.gecmis(session, ilan)
    girdi = sorular.ai_girdisi(ilan, alanlar, d, simdi, g)
    return alanlar, d, girdi, sorular.girdi_ozeti(girdi), g


def _ai_kaydi(session: Session, ilan_id: int, ozet: str) -> AiYaniti | None:
    return session.scalar(select(AiYaniti).where(
        AiYaniti.ilan_id == ilan_id, AiYaniti.tur == "sorular", AiYaniti.girdi_ozeti == ozet,
    ).order_by(AiYaniti.zaman.desc()).limit(1))


@router.get("/{ilan_id}/sorular", response_model=SoruListesi)
def soru_listesi(ilan_id: int, session: Session = Depends(get_session)):
    ilan = _getir(session, ilan_id)
    simdi = datetime.now(timezone.utc)
    alanlar, d, _, ozet, g = _soru_girdisi(session, ilan, simdi)
    kayit = _ai_kaydi(session, ilan.id, ozet)
    return SoruListesi(kural=sorular.kural_sorulari(ilan, alanlar, d, simdi, g),
                       ai=kayit.icerik["sorular"] if kayit else None, ai_kullanilabilir=ai.yapilandirildi())


@router.post("/{ilan_id}/sorular/ai", response_model=SoruListesi)
def ai_sorulari(ilan_id: int, session: Session = Depends(get_session)):
    if not ai.yapilandirildi():
        raise HTTPException(503, "Bulut AI kapalı: .env dosyasına ANTHROPIC_API_KEY ekleyin.")
    ilan = _getir(session, ilan_id)
    simdi = datetime.now(timezone.utc)
    alanlar, d, girdi, ozet, _ = _soru_girdisi(session, ilan, simdi)
    if _ai_kaydi(session, ilan.id, ozet) is None:
        try:
            yanit = ai.json_iste(sorular.AI_SISTEM, json.dumps(girdi, ensure_ascii=False, default=str), sorular.AI_SEMA)
        except Exception as e:
            raise HTTPException(502, f"Bulut AI yanıt vermedi: {type(e).__name__}")
        liste = [str(x).strip() for x in yanit.get("sorular", []) if str(x).strip()][:8]
        session.add(AiYaniti(ilan_id=ilan.id, tur="sorular", girdi_ozeti=ozet, icerik={"sorular": liste},
                             model=ayarlar.anthropic_model, zaman=simdi))
        session.commit()
    return soru_listesi(ilan_id, session)


@router.get("/{ilan_id}/pazarlik")
def pazarlik_onerisi(ilan_id: int, session: Session = Depends(get_session)) -> dict:
    ilan = _getir(session, ilan_id)
    detay = session.get(IlanDetayi, ilan.id)
    return pazarlik.oneri(ilan, session.get(Degerleme, ilan.id), detay.alanlar if detay else None,
                          datetime.now(timezone.utc), arac.gecmis(session, ilan))


class AyniAracGirdisi(BaseModel):
    diger_id: int


@router.post("/{ilan_id}/ayni-arac", response_model=IlanDetay)
def ayni_arac(ilan_id: int, girdi: AyniAracGirdisi, session: Session = Depends(get_session)):
    """Kullanıcı iki ilanın aynı araç olduğunu onaylar."""
    if girdi.diger_id == ilan_id:
        raise HTTPException(400, "İlan kendisiyle birleştirilemez")
    ilan, diger = _getir(session, ilan_id), _getir(session, girdi.diger_id)
    arac.birlestir(session, ilan, diger)
    session.commit()
    return _detay(session, ilan)


@router.delete("/{ilan_id}/arac", response_model=IlanDetay)
def araci_ayir(ilan_id: int, session: Session = Depends(get_session)):
    """İlanı bağlı olduğu araçtan çıkarır ("aynı araç değil"); bu çift bir daha otomatik birleşmez."""
    ilan = _getir(session, ilan_id)
    arac.ayir(session, ilan)
    session.commit()
    return _detay(session, ilan)


class RaporGirdisi(BaseModel):
    tur: Literal["tramer", "ekspertiz"]
    metin: str = Field(min_length=20, max_length=30000)


def _rapor_ciktisi(r, ilan: Ilan) -> dict:
    return {"id": r.id, "tur": r.tur, "alanlar": r.alanlar, "yorumlar": rapor.yorumla(r.alanlar, ilan),
            "kaynak": r.kaynak, "durum": r.durum, "zaman": r.zaman}


@router.post("/{ilan_id}/raporlar")
def rapor_analizi(ilan_id: int, g: RaporGirdisi, session: Session = Depends(get_session)) -> dict:
    ilan = _getir(session, ilan_id)
    r = rapor.analiz_et(session, ilan, g.tur, g.metin)
    session.commit()
    return _rapor_ciktisi(r, ilan)


@router.get("/{ilan_id}/raporlar")
def rapor_listesi(ilan_id: int, session: Session = Depends(get_session)) -> list[dict]:
    ilan = _getir(session, ilan_id)
    kayitlar = session.scalars(select(RaporAnalizi).where(RaporAnalizi.ilan_id == ilan.id)
                               .order_by(RaporAnalizi.zaman.desc(), RaporAnalizi.id.desc()).limit(10))
    return [_rapor_ciktisi(r, ilan) for r in kayitlar]


@router.post("/{ilan_id}/fotograflar/analiz", status_code=202)
def fotograf_analizi(ilan_id: int, arka: BackgroundTasks, session: Session = Depends(get_session)) -> dict:
    """Fotoğrafları yerel görsel modelle arka planda analiz eder; sonuç ilan detayındaki `fotograflar`da görünür."""
    _getir(session, ilan_id)
    if fotograf.ozet(session, ilan_id) is None:
        raise HTTPException(409, "Fotoğraf listesi yok: ilanın detayını yeniden tarayın")
    if not fotograf.baslat(ilan_id):
        raise HTTPException(409, "Başka bir fotoğraf analizi sürüyor; bitince yeniden deneyin")
    arka.add_task(fotograf.arka_planda_analiz, ilan_id)
    return {"durum": "basladi"}
