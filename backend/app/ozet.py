"""Günlük özet: günün kayıtlarından kural tabanlı gerçekler + isteğe bağlı kısa model yorumu.

Sayılar ve ilan listesi her zaman koddan gelir; model yalnızca 2-3 cümlelik yorum yazar ve
yorumda girdide olmayan bir sayı geçerse yorum atılır.
"""
import json
import logging
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from app import aciklama, ai
from app.config import ayarlar
from app.web_adresi import web_adresi
from app.degerleme import piyasa_metni
from app.models import Arama, Degerleme, FiyatGoruntusu, GunlukOzet, Ilan, IlanDetayi, Yakalama

FIRSAT_SINIRI = -8.0
COK_UCUZ = -15.0
EN_COK = 5
TELEGRAM_SINIRI = 4096
log = logging.getLogger(__name__)
SERBEST_SAYI = 10  # "2 ilan", "3 fırsat" gibi küçük sayılar her zaman serbest
EN_UZUN_YORUM = 600
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
         "Kasım", "Aralık"]


def _binlik(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def gun_araligi(gun: date) -> tuple[datetime, datetime]:
    bas = datetime.combine(gun, time.min, ZoneInfo(ayarlar.saat_dilimi))
    return bas, bas + timedelta(days=1)


def _uyarilar(detay: IlanDetayi | None, sapma: float | None, detay_eksik: bool = False) -> list[str]:
    u: list[str] = []
    if detay_eksik:
        u.append("detay eksik, hasar bilinmiyor")
    elif detay is None:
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
        "uyarilar": _uyarilar(session.get(IlanDetayi, i.id), sapma, i.detay_zamani is None),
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
    onceki = aliased(Ilan)
    yeni = session.scalar(select(func.count(Ilan.id)).where(
        Ilan.ilgilenmiyorum.is_(False), Ilan.ilk_gorulme >= bas, Ilan.ilk_gorulme < son,
        ~select(onceki.id).where(onceki.arac_id == Ilan.arac_id, onceki.ilk_gorulme < bas).exists()))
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
    return f"{web_adresi()}/ilanlar/{ilan_id}"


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


# --- Model yorumu ---

YORUM_SISTEM = (
    "Türkiye'de ikinci el araba arayan bir kişiye günün ilan özetini yorumluyorsun. Sana verilen JSON, "
    "günün kayıtlarından çıkarılmış gerçeklerdir. 2-3 kısa Türkçe cümleyle bugün önce hangi ilanlara "
    "bakması ve satıcıya neyi sorması gerektiğini söyle. Yalnızca girdideki bilgileri kullan; yeni bir sayı, "
    "fiyat veya tahmin uydurma. Sayı yazacaksan girdideki değeri aynen yaz (ör. 500.000 TL, %9). "
    "Kullanıcıya 'siz' diye hitap et. Listeyi tekrar etme, öncelik ve gerekçe ver."
)
YORUM_SEMA = {
    "type": "object",
    "properties": {"yorum": {"type": "string"}},
    "required": ["yorum"],
    "additionalProperties": False,
}
_SAYI = re.compile(r"\d+(?:[.,]\d+)*")


def yorum_girdisi(veri: dict) -> dict:
    """Modele gidecek girdi: ilan kimliği ve link yok, yalnızca araç özellikleri, fiyatlar ve uyarılar."""
    def sade(s: dict, ek: tuple[str, ...]) -> dict:
        ad = {"ad": "arac", "yil": "model_yili", "fiyat": "guncel_fiyat_tl", "sapma": "piyasa_degerine_gore_yuzde",
              "yeni": "bugun_ilk_kez_goruldu", "takip": "kullanici_takip_ediyor", "eski": "onceki_fiyat_tl",
              "dusus_yuzde": "bugunku_dusus_yuzde"}
        return {ad.get(k, k): s[k] for k in ("ad", "yil", "km", "fiyat", "sapma", "yeni", "takip", *ek, "uyarilar")}
    return {
        "kayit_adedi": veri["kayit"]["adet"],
        "aramalar": veri["kayit"]["aramalar"],
        "yeni_ilan": veri["yeni"],
        "piyasanin_altinda_sayisi": veri["firsat_sayisi"],
        "piyasanin_altinda": [sade(f, ()) for f in veri["firsatlar"]],
        "fiyati_dusen_sayisi": veri["dusen_sayisi"],
        "fiyati_dusenler": [sade(d, ("eski", "dusus_yuzde")) for d in veri["dusenler"]],
    }


def _sayi_coz(s: str) -> float:
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        return float(s.replace(".", ""))
    return float(s.replace(".", "", s.count(".") - 1 if "," in s else 0).replace(",", "."))


def _girdi_sayilari(deger, kume: set[float]) -> None:
    if isinstance(deger, bool) or deger is None:
        return
    if isinstance(deger, (int, float)):
        a = abs(deger)
        kume.update({round(a, 2), round(a, 1), float(round(a))})
    elif isinstance(deger, str):
        for m in _SAYI.findall(deger):
            kume.add(round(_sayi_coz(m), 2))
    elif isinstance(deger, dict):
        for v in deger.values():
            _girdi_sayilari(v, kume)
    elif isinstance(deger, list):
        for v in deger:
            _girdi_sayilari(v, kume)


def sayilar_tutarli(yorum: str, girdi: dict) -> bool:
    """Yorumdaki her sayı girdide (ya da küçük sayma sayısı) olmalı; yoksa model uydurmuş sayılır."""
    izinli: set[float] = set()
    _girdi_sayilari(girdi, izinli)
    for m in _SAYI.finditer(yorum):
        n = round(_sayi_coz(m.group()), 2)
        # "2 ilan" serbest; "%5", "5 bin TL" gibi yüzde/para/km sayıları küçük olsa da girdide olmalı
        birimli = yorum[max(m.start() - 1, 0):m.start()] == "%" or re.match(
            r"\s*(%|tl|bin|milyon|km|lira)", yorum[m.end():].lower())
        if n not in izinli and (birimli or not (n.is_integer() and n <= SERBEST_SAYI)):
            return False
    return True


def _ollama(kullanici: str) -> dict:
    with aciklama.ollama_istemcisi() as c:
        r = c.post(f"{ayarlar.ollama_url.rstrip('/')}/api/chat", json={
            "model": ayarlar.ollama_model,
            "messages": [{"role": "system", "content": YORUM_SISTEM}, {"role": "user", "content": kullanici}],
            "format": YORUM_SEMA, "stream": False, "options": {"temperature": 0.2},
        })
        r.raise_for_status()
        return json.loads(r.json()["message"]["content"])


def yorum_uret(veri: dict) -> tuple[str | None, str | None]:
    """Bulut anahtarı varsa bulut, yoksa (ya da hata verirse) yerel model. Hiçbiri olmazsa (None, None)."""
    if not (veri["firsatlar"] or veri["dusenler"]):
        return None, None
    girdi = yorum_girdisi(veri)
    kullanici = json.dumps(girdi, ensure_ascii=False)
    denemeler = []
    if ai.yapilandirildi():
        denemeler.append((f"bulut:{ayarlar.anthropic_model}",
                          lambda: ai.json_iste(YORUM_SISTEM, kullanici, YORUM_SEMA)))
    denemeler.append((f"ollama:{ayarlar.ollama_model}", lambda: _ollama(kullanici)))
    for kaynak, cagir in denemeler:
        try:
            ham = cagir()
        except Exception as e:  # model kapalı, zaman aşımı, bozuk JSON: sıradakine geç
            log.warning("özet yorumu alınamadı (%s): %s", kaynak, type(e).__name__)
            continue
        yorum = ham.get("yorum") if isinstance(ham, dict) else None
        if not isinstance(yorum, str) or not yorum.strip():
            continue
        yorum = " ".join(yorum.split())
        if len(yorum) > EN_UZUN_YORUM or not sayilar_tutarli(yorum, girdi):
            return None, f"{kaynak} (sayı tutmadı, atıldı)"
        return yorum, kaynak
    return None, None


# --- Kaydetme ve gönderme ---

def olustur(session: Session, gun: date, simdi: datetime, gonder: bool) -> GunlukOzet:
    """Günün özetini oluşturur ya da yeniler; o gün kayıt varsa ve istenirse bildirim gönderir."""
    from app import bildirim  # bildirim -> kayit -> ... döngüsünü önlemek için burada

    veri = topla(session, gun, simdi)
    session.commit()  # model yorumu saniyeler sürebilir: beklerken veritabanı işlemi açık kalmasın
    yorum, kaynak = yorum_uret(veri) if veri["kayit"]["adet"] else (None, None)
    m = metin(veri, yorum)
    o = session.get(GunlukOzet, gun)
    if o is None:
        o = GunlukOzet(tarih=gun, gonderildi=False)
        session.add(o)
    o.veri, o.metin, o.yorum, o.yorum_kaynagi, o.zaman = veri, m, yorum, kaynak, simdi
    session.flush()
    if gonder and veri["kayit"]["adet"]:
        o.gonderildi = bildirim.gonder(m, session) or o.gonderildi
    return o
