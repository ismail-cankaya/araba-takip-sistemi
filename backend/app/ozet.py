"""Günlük özet: günün kayıtlarından kural tabanlı gerçekler + isteğe bağlı kısa model yorumu.

Sayılar ve ilan listesi her zaman koddan gelir; model yalnızca 2-3 cümlelik yorum yazar ve
yorumda girdide olmayan bir sayı geçerse yorum atılır.
"""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import ayarlar
from app.degerleme import piyasa_metni
from app.models import Arama, Degerleme, FiyatGoruntusu, Ilan, IlanDetayi, Yakalama

FIRSAT_SINIRI = -8.0
COK_UCUZ = -15.0
EN_COK = 5
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
         "Kasım", "Aralık"]


def _binlik(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def gun_araligi(gun: date) -> tuple[datetime, datetime]:
    bas = datetime.combine(gun, time.min, ZoneInfo(ayarlar.saat_dilimi))
    return bas, bas + timedelta(days=1)


def _uyarilar(detay: IlanDetayi | None, sapma: float | None) -> list[str]:
    u: list[str] = []
    if detay is None:
        u.append("açıklama okunmadı")
    else:
        a = detay.alanlar or {}
        if a.get("agir_hasar"):
            u.append("ağır hasar kaydı")
        if a.get("tramer_tutari"):
            u.append(f"{_binlik(a['tramer_tutari'])} TL tramer")
        elif a.get("hasar_kaydi") is None:
            u.append("tramer bilgisi yok, sorun")
        if a.get("degisen_parcalar"):
            u.append("değişen: " + ", ".join(a["degisen_parcalar"]))
    if sapma is not None and sapma <= COK_UCUZ:
        u.append("piyasanın çok altında, nedenini sorun")
    return u


def _satir(session: Session, i: Ilan, sapma: float | None, bas: datetime, son: datetime) -> dict:
    return {
        "id": i.id, "ad": i.model_adi or "?", "yil": i.yil, "km": i.km, "fiyat": i.son_fiyat, "sapma": sapma,
        "yeni": bas <= i.ilk_gorulme < son, "takip": i.takip,
        "uyarilar": _uyarilar(session.get(IlanDetayi, i.id), sapma),
    }


def _dusenler(session: Session, bas: datetime, son: datetime) -> list[tuple[Ilan, int, int]]:
    adaylar = session.scalars(
        select(Ilan).where(Ilan.ilgilenmiyorum.is_(False), Ilan.id.in_(
            select(FiyatGoruntusu.ilan_id).where(FiyatGoruntusu.zaman >= bas, FiyatGoruntusu.zaman < son)))
    ).all()
    sonuc = []
    for i in adaylar:
        once = [f.fiyat for f in i.fiyatlar if f.zaman < bas]
        bugun = [f.fiyat for f in i.fiyatlar if bas <= f.zaman < son]
        eski = once[-1] if once else bugun[0]
        if bugun[-1] < eski:
            sonuc.append((i, eski, bugun[-1]))
    sonuc.sort(key=lambda t: (t[2] - t[1]) / t[1])
    return sonuc


def topla(session: Session, gun: date, simdi: datetime) -> dict:
    bas, son = gun_araligi(gun)
    kayitlar = session.execute(
        select(Yakalama.id, Arama.ad).join(Arama)
        .where(Yakalama.durum == "tamam", Yakalama.zaman >= bas, Yakalama.zaman < son)).all()
    yeni = session.scalar(select(func.count(Ilan.id)).where(
        Ilan.ilgilenmiyorum.is_(False), Ilan.ilk_gorulme >= bas, Ilan.ilk_gorulme < son))
    firsatlar = session.execute(
        select(Ilan, Degerleme.sapma_yuzde).join(Degerleme, Degerleme.ilan_id == Ilan.id)
        .where(Ilan.ilgilenmiyorum.is_(False), Ilan.son_gorulme >= bas, Ilan.son_gorulme < son,
               Degerleme.sapma_yuzde <= FIRSAT_SINIRI)
        .order_by(Degerleme.sapma_yuzde, Ilan.id)).all()
    dusenler = _dusenler(session, bas, son)
    sapmalar = dict(session.execute(select(Degerleme.ilan_id, Degerleme.sapma_yuzde).where(
        Degerleme.ilan_id.in_([i.id for i, _, _ in dusenler[:EN_COK]]))).all())
    return {
        "gun": gun.isoformat(),
        "kayit": {"adet": len(kayitlar), "aramalar": sorted({ad for _, ad in kayitlar})},
        "yeni": yeni or 0,
        "firsat_sayisi": len(firsatlar),
        "firsatlar": [_satir(session, i, s, bas, son) for i, s in firsatlar[:EN_COK]],
        "dusen_sayisi": len(dusenler),
        "dusenler": [
            {**_satir(session, i, sapmalar.get(i.id), bas, son), "eski": eski, "fiyat": yeni_f,
             "dusus_yuzde": round((eski - yeni_f) / eski * 100, 1)}
            for i, eski, yeni_f in dusenler[:EN_COK]
        ],
    }


def _baslik(gun: str) -> str:
    g = date.fromisoformat(gun)
    return f"Günlük özet · {g.day} {AYLAR[g.month - 1]}"


def _link(ilan_id: int) -> str:
    return f"{ayarlar.web_base_url.rstrip('/')}/ilanlar/{ilan_id}"


def metin(veri: dict, yorum: str | None) -> str:
    if not veri["kayit"]["adet"]:
        return f"{_baslik(veri['gun'])}\nBugün kayıt yapılmadı."
    k = veri["kayit"]
    bolumler = [
        f"{_baslik(veri['gun'])}\n{k['adet']} kayıt ({', '.join(k['aramalar'])}) · {veri['yeni']} yeni ilan · "
        f"{veri['dusen_sayisi']} fiyat düşüşü"
    ]
    if veri["firsatlar"]:
        satirlar = [f"Piyasanın altında ({veri['firsat_sayisi']}):"]
        for f in veri["firsatlar"]:
            parca = [f"- {f['ad']}" + (f" {f['yil']}" if f["yil"] else "")]
            if f["km"] is not None:
                parca.append(f"{_binlik(f['km'])} km")
            parca += [f"{_binlik(f['fiyat'])} TL", piyasa_metni(f["sapma"]), *f["uyarilar"]]
            satirlar.append(" · ".join(parca) + f"\n  {_link(f['id'])}")
        bolumler.append("\n".join(satirlar))
    if veri["dusenler"]:
        satirlar = [f"Fiyatı düşenler ({veri['dusen_sayisi']}):"]
        for d in veri["dusenler"]:
            ad = d["ad"] + (f" {d['yil']}" if d["yil"] else "")
            yuzde = f"{d['dusus_yuzde']:.1f}".replace(".", ",")
            satirlar.append(f"- {ad}: {_binlik(d['eski'])} → {_binlik(d['fiyat'])} TL (%{yuzde})\n  {_link(d['id'])}")
        bolumler.append("\n".join(satirlar))
    if yorum:
        bolumler.append(f"Yorum: {yorum}")
    return "\n\n".join(bolumler)
