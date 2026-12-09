"""Bildirimler: Telegram (bot ayarlıysa) ve web push (abone cihaz varsa)."""

import logging
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from app import push
from app.config import ayarlar
from app.db import SessionLocal
from app.degerleme import piyasa_metni
from app.kayit import YakalamaSonucu
from app.models import Arama, Ilan

log = logging.getLogger(__name__)
EN_COK_SATIR = 10
TELEGRAM_SINIRI = 4096


def _binlik(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _ilan_satiri(i: Ilan, sapma: float | None = None) -> str:
    parcalar = [i.model_adi or "?"]
    if i.yil:
        parcalar.append(str(i.yil))
    if i.km is not None:
        parcalar.append(f"{_binlik(i.km)} km")
    parcalar.append(f"{_binlik(i.son_fiyat)} TL")
    if i.il:
        parcalar.append(i.il)
    if sapma is not None:
        parcalar.append(piyasa_metni(sapma))
    return " · ".join(parcalar) + f"\n{i.url}"


def kayit_ozeti_metni(arama: Arama, sonuc: YakalamaSonucu, sapmalar: dict[int, float] | None = None,
                      uymayanlar: set[int] | None = None) -> str | None:
    """`uymayanlar`: öğrenilen tercihlere uymayan ilanlar; satır olarak yazılmaz, yalnızca sayılır."""
    if sonuc.ilk_kayit:
        return f"{arama.ad} · ilk kayıt: {sonuc.yakalama.okunan} ilan kaydedildi"
    yeniler = [i for i in sonuc.yeni_ilanlar if not i.ilgilenmiyorum]
    gizlenen = [i for i in yeniler if i.id in (uymayanlar or set())]
    yeniler = [i for i in yeniler if i.id not in (uymayanlar or set())]
    dusenler = [d for d in sonuc.dusenler if not d[0].ilgilenmiyorum]
    tekrar = [t for t in sonuc.tekrar if not t[0].ilgilenmiyorum]
    yeniden = [t for t in tekrar if t[0].kaynak == t[1].kaynak]
    diger_site = len(tekrar) - len(yeniden)
    if not yeniler and not dusenler and not tekrar and not gizlenen:
        return None
    bolumler = [arama.ad]
    if yeniler:
        satirlar = [f"{len(yeniler)} yeni ilan:"] + [_ilan_satiri(i, (sapmalar or {}).get(i.id)) for i in yeniler[:EN_COK_SATIR]]
        if len(yeniler) > EN_COK_SATIR:
            satirlar.append(f"ve {len(yeniler) - EN_COK_SATIR} ilan daha: {ayarlar.web_base_url}/ilanlar?arama_id={arama.id}")
        bolumler.append("\n".join(satirlar))
    if dusenler:
        satirlar = [f"Fiyatı düşen {len(dusenler)} ilan:"]
        for ilan, eski, yeni in dusenler[:EN_COK_SATIR]:
            yuzde = f"{(eski - yeni) / eski * 100:.1f}".replace(".", ",")
            satirlar.append(f"{ilan.model_adi}: {_binlik(eski)} → {_binlik(yeni)} TL (%{yuzde})\n{ilan.url}")
        if len(dusenler) > EN_COK_SATIR:
            satirlar.append(
                f"ve {len(dusenler) - EN_COK_SATIR} ilan daha: "
                f"{ayarlar.web_base_url}/ilanlar?arama_id={arama.id}&siralama=dusus"
            )
        bolumler.append("\n".join(satirlar))
    if gizlenen:
        bolumler.append(f"{len(gizlenen)} yeni ilan tercihlerinize uymadığı için listelenmedi: "
                        f"{ayarlar.web_base_url}/ilanlar?arama_id={arama.id}")
    if yeniden:
        satirlar = [f"Yeniden yayınlanan {len(yeniden)} ilan:"]
        for i, o in yeniden[:EN_COK_SATIR]:
            satirlar.append(f"{i.model_adi}: önceki ilan {_binlik(o.son_fiyat)} TL, "
                            f"şimdi {_binlik(i.son_fiyat)} TL\n{i.url}")
        bolumler.append("\n".join(satirlar))
    if diger_site:
        bolumler.append(f"{diger_site} ilan diğer sitede zaten vardı")
    metin = "\n\n".join(bolumler)
    return metin if len(metin) <= TELEGRAM_SINIRI else metin[: TELEGRAM_SINIRI - 1] + "…"


def hatirlatma_metni(arama: Arama, linkler: list[str], son_kayit: datetime | None, simdi: datetime) -> str:
    if son_kayit is None:
        durum = "henüz kayıt yok"
    else:
        saat = int((simdi - son_kayit).total_seconds() // 3600)
        durum = f"son kayıt {saat} saat önce" if saat >= 1 else "son kayıt 1 saatten yeni"
    satirlar = [f"{arama.ad}: bakma zamanı · {durum}", *linkler, f"{ayarlar.web_base_url}/aramalar/{arama.id}"]
    return "\n".join(satirlar)


def gonder(metin: str, session: Session | None = None) -> bool:
    """Telegram'a ve push abonesi cihazlara gönderir; en az biri ulaştıysa True."""
    telegram = _telegram(metin)
    try:
        satirlar = metin.split("\n", 1)
        baslik, govde = satirlar[0][:120], (satirlar[1] if len(satirlar) > 1 else "")[:400]
        if session is not None:
            n = push.gonder(session, baslik, govde)
            session.commit()
        else:
            with SessionLocal() as s:
                n = push.gonder(s, baslik, govde)
                s.commit()
    except Exception as e:  # push hatası Telegram'ı ve çağıranı bozmasın
        log.warning("Push bildirimi gönderilemedi: %s", type(e).__name__)
        n = 0
    return telegram or n > 0


def kayit_bildirimi_gonder(metin: str) -> bool:
    """Kayıt özeti: KAYIT_PUSH kapalıysa yalnızca Telegram'a (bilgisayar başındayken telefon susar)."""
    return gonder(metin) if ayarlar.kayit_push else _telegram(metin)


def _telegram(metin: str) -> bool:
    if not ayarlar.telegram_bot_token or not ayarlar.telegram_chat_id:
        return False
    try:
        r = httpx.post(
            f"https://api.telegram.org/bot{ayarlar.telegram_bot_token}/sendMessage",
            json={"chat_id": ayarlar.telegram_chat_id, "text": metin, "disable_web_page_preview": True},
            timeout=15,
        )
        r.raise_for_status()
        return True
    except httpx.HTTPError as e:
        log.warning("Telegram mesajı gönderilemedi: %s", type(e).__name__)
        return False


CANLI_GORUNUM = "http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale"


def kullanici_bekleniyor_metni(site: str, sebep: str) -> str:
    return (f"Tarama sizi bekliyor: {sebep}\n"
            f"Canlı görünümden çözüp Taramalar sayfasında Devam'a basın: {CANLI_GORUNUM}\n"
            f"{ayarlar.web_base_url}/taramalar")


def tarama_ozeti_metni(arama: Arama, kayit_metni: str | None, is_) -> str | None:
    """Kayıt özeti + detaylı modda açıklama analizi sayısı; söylenecek bir şey yoksa None."""
    ek = []
    if is_.mod == "detayli" and (is_.analiz_edilen or is_.aciklama_okunamayan):
        satir = f"{is_.analiz_edilen} açıklama analiz edildi"
        if is_.aciklama_okunamayan:
            satir += f", {is_.aciklama_okunamayan} açıklama okunamadı"
        ek.append(satir)
    if kayit_metni is None and not ek:
        return None
    bolumler = [kayit_metni or arama.ad, *ek]
    metin = "\n\n".join(bolumler)
    return metin if len(metin) <= TELEGRAM_SINIRI else metin[: TELEGRAM_SINIRI - 1] + "…"
