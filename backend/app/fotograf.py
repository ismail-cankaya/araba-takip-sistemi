"""İlan fotoğraflarının yerel görsel modelle analizi.

Detay taraması sayfadaki fotoğraf adreslerini kaydeder (liste_kaydet). Analiz her fotoğrafı indirir, 512 px'te
sınıflandırır (dış, iç, motor/bagaj, ekspertiz raporu, tramer ekranı, diğer belge, diğer); ekspertiz raporu ve tramer
ekranını 1536 px'te okur. Ekspertiz 13 sabit parçalı kapalı şemayla okunur (serbest listede model parça uyduruyor);
tramer ekranından yalnızca kayıt tarihleri ve tutarlar alınır.

Fotoğraflar diske yazılmaz, yalnızca bellekte işlenir; saklanan tek şey okunan bilgidir. Tramer ekranındaki şasi no,
plaka ve kişi bilgisi saklanmaz. Görsel model yereldir (Ollama); fotoğraflar buluta gönderilmez.
"""
import base64
import io
import json
import re
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

import httpx
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import risk
from app.config import ayarlar
from app.db import SessionLocal
from app.hasar import PARCALAR
from app.models import Ilan, IlanFotografi

SURUM = 1
EN_COK_FOTO = 40
SINIF_KENAR = 512
BELGE_KENAR = 1536  # ekspertiz şemasında 1280 px'te doğruluk çöküyor (2/13), 1536 px'te 12/13
EN_AZ_OKUNAN_PARCA = 4
EN_BUYUK_TRAMER = 5_000_000
EN_BUYUK_FOTO = 15 * 1024 * 1024

SINIFLAR = ["dis", "ic", "motor_bagaj", "ekspertiz_raporu", "tramer_ekrani", "diger_belge", "diger"]
BELGELER = {"ekspertiz_raporu", "tramer_ekrani"}

# --- fotoğraf adresleri ---

_ARABAM = re.compile(r"(https?://[\w.-]+/)?ilanfotograflari/([\d/]+?)/(\d+)/([0-9a-f-]{36})_image_for_silan_(\d+)_")
_SAHIBINDEN = re.compile(r"https?://i\d*\.shbdn\.com/photos/([\w/]+?/)?(x16_|x5_|big_|lthmb_|thmb_)?([\w-]+)\.(jpe?g|webp)")
_SAHIBINDEN_BOY = {"x16_": 5, "x5_": 4, "big_": 3, "": 2, "lthmb_": 1, "thmb_": 0}


def foto_adresleri(site: str, html: str, ilan_no: str | None) -> list[str]:
    """Detay sayfasındaki, yalnızca bu ilana ait fotoğrafların büyük sürümleri, sayfadaki sırayla.
    Benzer ilanlar bölümündeki başka ilanların fotoğrafları ilan numarasıyla elenir."""
    if not ilan_no:
        return []
    adresler: dict[str, str] = {}
    if site == "arabam":
        for m in _ARABAM.finditer(html):
            if m.group(3) != ilan_no or m.group(5) != ilan_no or m.group(4) in adresler:
                continue
            kok = m.group(1) or "https://arbstorage.mncdn.com/"
            adresler[m.group(4)] = (f"{kok}ilanfotograflari/{m.group(2)}/{ilan_no}/{m.group(4)}"
                                    f"_image_for_silan_{ilan_no}_1920x1080.jpg")
    elif site == "sahibinden":
        boy: dict[str, int] = {}
        for m in _SAHIBINDEN.finditer(html):
            ad = m.group(3)
            if not ad.startswith(ilan_no):
                continue
            b = _SAHIBINDEN_BOY[m.group(2) or ""]
            if ad not in adresler or b > boy[ad]:
                adresler[ad], boy[ad] = m.group(0), b
    return list(adresler.values())[:EN_COK_FOTO]


def liste_kaydet(session: Session, ilan: Ilan, adresler: list[str], simdi: datetime) -> None:
    """Fotoğraf listesini kaydeder. Yeni adresler analiz bekler; sayfadan kalkanlar pasif olur (silinmez: satıcının
    ekspertiz fotoğrafını kaldırması da bir bilgidir). Boş liste (sayfa okunamadı) mevcut kayıtlara dokunmaz."""
    if not adresler:
        return
    mevcut = {f.url: f for f in session.scalars(select(IlanFotografi).where(IlanFotografi.ilan_id == ilan.id))}
    for sira, url in enumerate(adresler):
        f = mevcut.get(url)
        if f is None:
            session.add(IlanFotografi(ilan_id=ilan.id, url=url, sira=sira, aktif=True, durum="bekliyor",
                                      ilk_gorulme=simdi))
        else:
            f.sira, f.aktif = sira, True
    for url, f in mevcut.items():
        if url not in adresler:
            f.aktif = False
    session.flush()


# --- model ---

def indirme_istemcisi() -> httpx.Client:
    return httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})


def gorsel_istemcisi() -> httpx.Client:
    return httpx.Client(timeout=300)


def _hazirla(veri: bytes, kenar: int) -> str:
    """Görseli en uzun kenarı `kenar` olacak şekilde küçültür (büyütmez), JPEG base64 döner."""
    im = Image.open(io.BytesIO(veri))
    im = im.convert("RGB")
    im.thumbnail((kenar, kenar))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return base64.b64encode(b.getvalue()).decode()


def _sor(sistem: str, metin: str, resim: str, sema: dict, num_ctx: int) -> dict:
    with gorsel_istemcisi() as c:
        r = c.post(f"{ayarlar.ollama_url.rstrip('/')}/api/chat", json={
            "model": ayarlar.ollama_gorsel_model, "stream": False, "format": sema, "keep_alive": "5m",
            "options": {"temperature": 0, "num_ctx": num_ctx, "num_predict": 1500},
            "messages": [{"role": "system", "content": sistem}, {"role": "user", "content": metin, "images": [resim]}],
        })
        r.raise_for_status()
        cevap = json.loads(r.json()["message"]["content"])
    if not isinstance(cevap, dict):
        raise ValueError("model nesne döndürmedi")
    return cevap


SINIF_SEMA = {"type": "object", "properties": {"sinif": {"type": "string", "enum": SINIFLAR}}, "required": ["sinif"]}
SINIF_SISTEM = (
    "İkinci el araç ilanı fotoğrafını sınıflandır. dis: aracın dışı. ic: kabin, koltuk, gösterge. motor_bagaj: motor "
    "bölmesi, bagaj, lastik. ekspertiz_raporu: ekspertiz raporu ya da boya/değişen şeması. tramer_ekrani: hasar "
    "kaydı/tramer sorgu sonucu (SBM, e-Devlet, SMS ekranı). diger_belge: başka yazı/tablo (taksit, reklam, ruhsat). "
    "diger: hiçbiri.")

_DURUMLAR = ["orijinal", "lokal_boyali", "boyali", "degisen", "belirsiz"]
EKSPERTIZ_SEMA = {"type": "object", "properties": {"parcalar": {
    "type": "object", "properties": {p: {"type": "string", "enum": _DURUMLAR} for p in PARCALAR},
    "required": PARCALAR}}, "required": ["parcalar"]}
EKSPERTIZ_SISTEM = (
    "Bir araç ekspertiz raporunu ya da boya/değişen şemasını okuyorsun. Şemada parçaların durumu parçanın üstüne "
    "yazılmış etiketle (ör. 'BOYANMIŞ', 'İŞLEM GÖRMÜŞ BOYANMIŞ', 'LOKAL BOYALI', 'DEĞİŞMİŞ', 'DEĞİŞEN', 'ORİJİNAL') ya "
    "da renkle gösterilir; renk kullanılıyorsa şemadaki renk açıklamasına bak. Her parçanın durumunu yalnızca o "
    "parçanın üstündeki etikete ya da renge göre ver: boyanmış/boyalı → boyali, lokal boyalı → lokal_boyali, "
    "değişmiş/değişen → degisen, etiketsiz ve renksiz → orijinal. Okuyamadığın parçaya belirsiz yaz. "
    "Görünüşler ÖN, ARKA, SOL, SAĞ diye adlandırılmışsa yan parçaların sol/sağını bu başlıklardan al; yan "
    "görünüşte ön taraf aracın farlarının olduğu uçtur.")
# Bir etiketin bütün parçalara yayılması bilinen bir okuma hatası (ilk istemde 13 parçanın 13'ü "değişen" çıktı)
EN_COK_DEGISEN = 9

TRAMER_SEMA = {"type": "object", "properties": {
    "hasar_kaydi_yok": {"type": "boolean"},
    "kayitlar": {"type": "array", "items": {"type": "object", "properties": {
        "tarih": {"type": ["string", "null"]}, "tutar_tl": {"type": ["number", "null"]}},
        "required": ["tarih", "tutar_tl"]}}},
    "required": ["hasar_kaydi_yok", "kayitlar"]}
TRAMER_SISTEM = (
    "Bir araç hasar kaydı (tramer) sorgu sonucunu okuyorsun. Her hasar kaydı satırının tarihini (GG.AA.YYYY) ve TL "
    "tutarını yaz. Görselde hasar kaydı bulunmadığı yazıyorsa hasar_kaydi_yok true ve kayitlar boş olsun. Yalnızca "
    "görselde açıkça görüneni yaz. Şasi no, plaka, kişi adı ya da telefon yazma.")

_ESLE = {"orijinal": "orijinal", "lokal_boyali": "lokal", "boyali": "boyali", "degisen": "degisen"}


def _ekspertiz(cevap: dict) -> dict:
    ham = cevap.get("parcalar") if isinstance(cevap.get("parcalar"), dict) else {}
    parcalar = {p: _ESLE[ham[p]] for p in PARCALAR if ham.get(p) in _ESLE}
    if sum(d == "degisen" for d in parcalar.values()) > EN_COK_DEGISEN:
        return {"parcalar": parcalar, "okunabilir": False, "supheli": "parçaların neredeyse hepsi değişen okundu"}
    return {"parcalar": parcalar, "okunabilir": len(parcalar) >= EN_AZ_OKUNAN_PARCA}


def _tarih(t) -> str | None:
    if not isinstance(t, str):
        return None
    if m := re.fullmatch(r"\s*(\d{1,2})[./-](\d{1,2})[./-](\d{4})\s*", t):
        g, a, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    elif m := re.fullmatch(r"\s*(\d{4})-(\d{1,2})-(\d{1,2})\s*", t):
        y, a, g = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        return None
    return f"{y:04d}-{a:02d}-{g:02d}" if 1990 <= y <= 2100 and 1 <= a <= 12 and 1 <= g <= 31 else None


def _tramer(cevap: dict) -> dict:
    kayitlar = []
    for k in cevap.get("kayitlar") or []:
        if not isinstance(k, dict):
            continue
        tutar = k.get("tutar_tl")
        if isinstance(tutar, bool) or not isinstance(tutar, int | float) or not 0 < tutar <= EN_BUYUK_TRAMER:
            continue
        kayitlar.append({"tarih": _tarih(k.get("tarih")), "tutar": round(float(tutar), 2)})
    yok = cevap.get("hasar_kaydi_yok") is True and not kayitlar
    return {"kayitlar": kayitlar, "toplam": round(sum(k["tutar"] for k in kayitlar), 2) if kayitlar else None,
            "hasar_kaydi_yok": yok, "okunabilir": bool(kayitlar) or yok}


def _isle(veri: bytes) -> tuple[str, dict | None]:
    sinif = _sor(SINIF_SISTEM, "Bu fotoğrafın sınıfı?", _hazirla(veri, SINIF_KENAR), SINIF_SEMA, 4096).get("sinif")
    if sinif not in SINIFLAR:
        raise ValueError(f"geçersiz sınıf: {sinif!r}")
    if sinif == "ekspertiz_raporu":
        return sinif, _ekspertiz(_sor(EKSPERTIZ_SISTEM, "Parçaların durumunu yaz.", _hazirla(veri, BELGE_KENAR),
                                      EKSPERTIZ_SEMA, 6144))
    if sinif == "tramer_ekrani":
        return sinif, _tramer(_sor(TRAMER_SISTEM, "Hasar kayıtlarını yaz.", _hazirla(veri, BELGE_KENAR),
                                   TRAMER_SEMA, 6144))
    return sinif, None


def _indir(url: str) -> bytes:
    with indirme_istemcisi() as c:
        r = c.get(url)
        r.raise_for_status()
        if len(r.content) > EN_BUYUK_FOTO:
            raise ValueError("fotoğraf çok büyük")
        return r.content


# --- analiz ---

_calisan: set[int] = set()  # aynı anda tek analiz: görsel model ekran kartını tek başına dolduruyor


def calisiyor_mu(ilan_id: int | None = None) -> bool:
    return bool(_calisan) if ilan_id is None else ilan_id in _calisan


def analiz_et(session: Session, ilan_id: int, simdi: datetime | None = None) -> dict:
    """Bekleyen ya da eski sürümle analiz edilmiş aktif fotoğrafları analiz eder. Model erişilemezse durur (kalanlar
    bekler); indirme ya da tek fotoğraf hatası o fotoğrafı "hata" yapar, diğerleri sürer."""
    simdi = simdi or datetime.now(timezone.utc)
    bekleyenler = [(f.id, f.url) for f in session.scalars(
        select(IlanFotografi).where(IlanFotografi.ilan_id == ilan_id, IlanFotografi.aktif.is_(True),
                                    (IlanFotografi.durum != "tamam") | (IlanFotografi.surum < SURUM))
        .order_by(IlanFotografi.sira))]
    edilen = hatali = 0
    for i, (foto_id, url) in enumerate(bekleyenler):
        session.commit()  # indirme ve model saniyeler sürer: beklerken veritabanı işlemi açık kalmasın
        try:
            veri = _indir(url)
        except Exception as e:  # 404, zaman aşımı...
            _yaz(session, foto_id, "hata", None, None, f"İndirilemedi: {type(e).__name__}: {str(e)[:150]}", simdi)
            hatali += 1
            continue
        try:
            Image.open(io.BytesIO(veri)).verify()
        except Exception as e:
            _yaz(session, foto_id, "hata", None, None, f"Görüntü değil: {type(e).__name__}", simdi)
            hatali += 1
            continue
        try:
            sinif, okuma = _isle(veri)
        except (httpx.HTTPStatusError, httpx.TransportError) as e:  # model kapalı ya da yanıt vermiyor: dur
            session.commit()
            return {"analiz_edilen": edilen, "hatali": hatali, "kalan": len(bekleyenler) - i,
                    "hata": f"Görsel model: {type(e).__name__}: {str(e)[:150]}"}
        except Exception as e:  # geçersiz JSON, şema dışı cevap
            _yaz(session, foto_id, "hata", None, None, f"Model cevabı: {type(e).__name__}: {str(e)[:150]}", simdi)
            hatali += 1
            continue
        finally:
            del veri
        _yaz(session, foto_id, "tamam", sinif, okuma, None, simdi)
        edilen += 1
        if sinif in BELGELER:  # belge okundu: risk profili hemen güncellensin
            risk.guncelle(session, session.get(Ilan, ilan_id))
    session.commit()
    return {"analiz_edilen": edilen, "hatali": hatali, "kalan": 0}


def _yaz(session: Session, foto_id: int, durum: str, sinif, okuma, hata, simdi) -> None:
    f = session.get(IlanFotografi, foto_id)
    f.durum, f.sinif, f.okuma, f.hata, f.zaman = durum, sinif, okuma, hata, simdi
    f.model, f.surum = ayarlar.ollama_gorsel_model, SURUM
    session.flush()


@contextmanager
def oturum_ac() -> Iterator[Session]:
    with SessionLocal() as s:
        yield s


def arka_planda_analiz(ilan_id: int) -> None:
    """API'nin arka plan görevi: kendi oturumuyla çalışır, bitince kilidi bırakır."""
    try:
        with oturum_ac() as s:
            analiz_et(s, ilan_id)
    finally:
        _calisan.discard(ilan_id)


def baslat(ilan_id: int) -> bool:
    """Kilidi alır; başka analiz sürüyorsa False."""
    if _calisan:
        return False
    _calisan.add(ilan_id)
    return True


def ozet(session: Session, ilan_id: int) -> dict | None:
    """API için: sınıf sayıları, okunan belgeler ve durum. Fotoğraf listesi yoksa None."""
    fotolar = list(session.scalars(select(IlanFotografi).where(IlanFotografi.ilan_id == ilan_id)
                                   .order_by(IlanFotografi.sira, IlanFotografi.id)))
    if not fotolar:
        return None
    aktif = [f for f in fotolar if f.aktif]
    siniflar: dict[str, int] = {}
    for f in aktif:
        if f.durum == "tamam" and f.sinif:
            siniflar[f.sinif] = siniflar.get(f.sinif, 0) + 1

    def belge(sinif):  # kaldırılan belge fotoğrafları da gösterilir: satıcı raporu sonradan silmiş olabilir
        return [{"url": f.url, "sira": f.sira, "aktif": f.aktif, "okuma": f.okuma, "zaman": f.zaman}
                for f in fotolar if f.durum == "tamam" and f.sinif == sinif]

    zamanlar = [f.zaman for f in aktif if f.zaman]
    return {
        "toplam": len(aktif), "analiz_edilen": sum(f.durum == "tamam" for f in aktif),
        "bekleyen": sum(f.durum == "bekliyor" for f in aktif), "hatali": sum(f.durum == "hata" for f in aktif),
        "siniflar": siniflar, "ekspertiz": belge("ekspertiz_raporu"), "tramer": belge("tramer_ekrani"),
        "calisiyor": calisiyor_mu(ilan_id), "model": ayarlar.ollama_gorsel_model,
        "zaman": max(zamanlar) if zamanlar else None,
    }
