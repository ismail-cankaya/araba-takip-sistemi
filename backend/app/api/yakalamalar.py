from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import bildirim
from app.db import get_session
from app.kayit import yakalama_isle
from app.models import Arama, Yakalama
from app.semalar import YakalamaCikti, YakalamaGirdi, YakalamaSatiri

router = APIRouter(prefix="/api/yakalamalar", tags=["yakalamalar"])


@router.post("", response_model=YakalamaCikti)
def kaydet(girdi: YakalamaGirdi, arka: BackgroundTasks, session: Session = Depends(get_session)):
    arama = session.get(Arama, girdi.arama_id)
    if arama is None:
        raise HTTPException(404, "Arama bulunamadı")
    sonuc = yakalama_isle(session, arama, girdi.kaynak, girdi.sayfa_url, girdi.veri)
    metin = bildirim.kayit_ozeti_metni(arama, sonuc) if sonuc.yakalama.durum == "tamam" else None
    y = sonuc.yakalama
    cikti = YakalamaCikti(
        durum=y.durum, okunan=y.okunan, yeni=y.yeni, fiyat_degisen=y.fiyat_degisen,
        dusen=len(sonuc.dusenler), filtre_disi=y.filtre_disi, atlanan=y.atlanan,
        site_toplam=y.site_toplam, sayfa_no=y.sayfa_no, site_toplam_sayfa=y.site_toplam_sayfa,
        hata_mesaji=y.hata_mesaji,
    )
    session.commit()
    if metin and arama.bildirim:
        arka.add_task(bildirim.gonder, metin)
    return cikti


@router.get("", response_model=list[YakalamaSatiri])
def listele(arama_id: int | None = None, adet: int = 50, session: Session = Depends(get_session)):
    sorgu = select(Yakalama, Arama.ad).join(Arama).order_by(Yakalama.zaman.desc(), Yakalama.id.desc())
    if arama_id is not None:
        sorgu = sorgu.where(Yakalama.arama_id == arama_id)
    satirlar = session.execute(sorgu.limit(min(adet, 500))).all()
    return [
        YakalamaSatiri(arama_adi=ad, **{k: getattr(y, k) for k in YakalamaSatiri.model_fields if k != "arama_adi"})
        for y, ad in satirlar
    ]
