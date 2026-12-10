"""İlan açıklamasından hasar, tramer, boya/değişen ve satış sinyallerini çıkarma.

Önce kural tabanlı çıkarım yapılır, sonra yerel Ollama modeli JSON şemasıyla sorulur;
modelin bulduğu değerler kuralınkinin üstüne yazılır. Ham açıklama metni saklanmaz,
yalnızca çıkarılan alanlar ve metnin özeti (sha256) saklanır.
"""
import hashlib
import json
import re
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from app import hasar
from app.config import ayarlar
from app.models import Ilan, IlanDetayi

EN_UZUN = 6000
BOOL_ALANLAR = ["hasar_kaydi", "agir_hasar", "ekspertiz_var", "takas", "acil", "pazarlik"]
LISTE_ALANLAR = ["boyali_parcalar", "lokal_boyali_parcalar", "degisen_parcalar"]
ALANLAR = ["hasar_kaydi", "tramer_tutari", "agir_hasar", *LISTE_ALANLAR,
           "ekspertiz_var", "takas", "acil", "pazarlik", "sinyaller"]

_TELEFON = re.compile(r"\+?\d[\d\s().-]{8,}\d")
_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_SAYI = r"(\d{1,3}(?:[.\s]\d{3})+|\d+(?:,\d+)?)"
_TRAMER_ONCE = re.compile(_SAYI + r"\s*(bin)?\s*(?:tl|₺|lira)?\s*(?:l[ıi]k\s*)?(?:tramer|hasar kayd)")
_TRAMER_SONRA = re.compile(
    r"(?:tramer|hasar kayd[ıi])\w*\s*(?:kayd[ıi]\w*\s*)?[:=]?\s*" + _SAYI + r"\s*(bin)?\s*(?:tl|₺|lira)?")


def temizle(metin: str) -> str:
    """Telefon ve e-postaları siler, boşlukları sadeleştirir, uzunluğu sınırlar."""
    def telefon_mu(m: re.Match) -> str:
        return "[telefon]" if sum(c.isdigit() for c in m.group()) >= 10 else m.group()

    t = _EPOSTA.sub("[e-posta]", metin)
    t = _TELEFON.sub(telefon_mu, t)
    return re.sub(r"\s+", " ", t).strip()[:EN_UZUN]


def _kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _sayi(deger: str, bin_: str | None) -> int:
    n = float(re.sub(r"[.\s]", "", deger).replace(",", "."))
    return int(n * 1000 if bin_ else n)


def _ara(desen: str, metin: str) -> bool:
    return re.search(desen, metin) is not None


def kural_cikar(metin: str) -> dict:
    t = _kucuk(metin)
    a: dict = {k: None for k in ALANLAR}
    a["sinyaller"] = []

    m = _TRAMER_ONCE.search(t) or _TRAMER_SONRA.search(t)
    if m:
        a["tramer_tutari"] = _sayi(m.group(1), m.group(2))
    if _ara(r"tramersiz|(?<!ağır )(?:tramer|hasar) kayd[ıi]\s*(?:yok|bulunmam)|(?<!ağır )hasar kay[ıi]ts[ıi]z|tramer yok", t) \
            and not a["tramer_tutari"]:
        a["hasar_kaydi"] = False
    elif a["tramer_tutari"] or _ara(r"(?:tramer|hasar) kayd[ıi] (?:var|mevcut)|tramerli", t):
        a["hasar_kaydi"] = True

    if _ara(r"ağır hasars[ıi]z|ağır hasar (?:kayd[ıi] )?yok|ağır hasar kay[ıi]tl[ıi] değil", t):
        a["agir_hasar"] = False
    elif _ara(r"ağır hasar kay[ıi]tl[ıi]|ağır hasarl[ıi]", t):
        a["agir_hasar"] = True

    if _ara(r"(?<!motor )(?<!şanzıman )(?<!mekanik )(?<!mekanik olarak )(?<!motoru )hatas[ıi]z", t):
        a["boyali_parcalar"] = a["lokal_boyali_parcalar"] = a["degisen_parcalar"] = []
    if _ara(r"boyas[ıi]z", t):
        a["boyali_parcalar"] = a["lokal_boyali_parcalar"] = []
    if _ara(r"değişens[ıi]z", t):
        a["degisen_parcalar"] = []

    if _ara(r"takas (?:olmaz|yok|düşünülmüyor|kabul edilmez|yapılmaz)|takass[ıi]z", t):
        a["takas"] = False
    elif _ara(r"takas (?:olur|yapılır|düşünülür|kabul)|takasa açık", t):
        a["takas"] = True
    if _ara(r"\bacil\b", t):
        a["acil"] = True
    if _ara(r"pazarl[ıi]k (?:yok|payı yok|olmaz)|pazarl[ıi]ks[ıi]z|son fiyat", t):
        a["pazarlik"] = False
    elif _ara(r"pazarl[ıi]k (?:payı )?(?:var|olur|mevcut)|pazarl[ıi]kl[ıi]", t):
        a["pazarlik"] = True
    if _ara(r"ekspertiz(?:li| raporu| rapor)", t) and not _ara(r"ekspertiz\w* (?:yok|yaptırılmadı)", t):
        a["ekspertiz_var"] = True
    return a


_DIZI = {"type": ["array", "null"], "items": {"type": "string"}}
SEMA = {
    "type": "object",
    "properties": {
        "hasar_kaydi": {"type": ["boolean", "null"]},
        "tramer_tutari": {"type": ["integer", "null"]},
        "agir_hasar": {"type": ["boolean", "null"]},
        "boyali_parcalar": _DIZI,
        "lokal_boyali_parcalar": _DIZI,
        "degisen_parcalar": _DIZI,
        "ekspertiz_var": {"type": ["boolean", "null"]},
        "takas": {"type": ["boolean", "null"]},
        "acil": {"type": ["boolean", "null"]},
        "pazarlik": {"type": ["boolean", "null"]},
        "sinyaller": {"type": "array", "items": {"type": "string"}},
    },
    "required": ALANLAR,
}

SISTEM = """İkinci el otomobil ilanı açıklamasından bilgi çıkarıyorsun. Kurallar:
- Yalnızca metinde açıkça yazanı çıkar. Metinde geçmeyen her alan null olmalı; tahmin etme.
- hasar_kaydi: tramer/hasar kaydı var mı. tramer_tutari: TL cinsinden tam sayı ("12 bin" = 12000).
- Parçaları metindeki ifadeye göre doğru listeye koy: "lokal boyalı" -> lokal_boyali_parcalar, "boyalı" -> boyali_parcalar, "değişen" -> degisen_parcalar. Bir parça yalnızca bir listede olur.
- Parça adlarını kısa, küçük harfli ve Türkçe karakterlerle yaz (ör. "sol ön çamurluk").
- "boyasız" ise iki boya listesi boş dizi; "değişensiz" ise değişen listesi boş dizi; "hatasız" ise üç liste boş dizi.
- takas, acil, pazarlik: yalnızca metin bunlardan açıkça söz ediyorsa true/false, yoksa null.
- sinyaller: alıcının bilmesi gereken en çok 5 kısa not; kişi adı veya iletişim bilgisi yazma.

Örnek metin: "2015 model, 140 bin km. Sağ arka kapı boyalı, sol ön çamurluk lokal boyalı, bagaj kapağı değişen. 8 bin TL tramer. Takas olur. Triger 130 binde değişti."
Örnek çıktı: {"hasar_kaydi": true, "tramer_tutari": 8000, "agir_hasar": null, "boyali_parcalar": ["sağ arka kapı"], "lokal_boyali_parcalar": ["sol ön çamurluk"], "degisen_parcalar": ["bagaj kapağı"], "ekspertiz_var": null, "takas": true, "acil": null, "pazarlik": null, "sinyaller": ["triger 130.000 km'de değişmiş"]}"""


def ollama_istemcisi() -> httpx.Client:
    return httpx.Client(timeout=180)


def _dogrula(ham: dict) -> dict:
    a: dict = {}
    for k in BOOL_ALANLAR:
        a[k] = ham.get(k) if isinstance(ham.get(k), bool) else None
    t = ham.get("tramer_tutari")
    a["tramer_tutari"] = int(t) if isinstance(t, (int, float)) and not isinstance(t, bool) and t >= 0 else None
    for k in LISTE_ALANLAR:
        v = ham.get(k)
        a[k] = [str(x).strip()[:60] for x in v if str(x).strip()][:12] if isinstance(v, list) else None
    s = ham.get("sinyaller")
    a["sinyaller"] = [temizle(str(x))[:100] for x in s if str(x).strip()][:5] if isinstance(s, list) else []
    return a


def ollama_cikar(metin: str) -> dict:
    with ollama_istemcisi() as c:
        r = c.post(f"{ayarlar.ollama_url.rstrip('/')}/api/chat", json={
            "model": ayarlar.ollama_model,
            "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": metin}],
            "format": SEMA,
            "stream": False,
            "options": {"temperature": 0},
        })
        r.raise_for_status()
        ham = json.loads(r.json()["message"]["content"])
    if not isinstance(ham, dict):
        raise ValueError("model nesne döndürmedi")
    return _dogrula(ham)


def birlestir(kural: dict, model: dict) -> dict:
    a = {k: model.get(k) if model.get(k) is not None else kural.get(k) for k in ALANLAR if k != "sinyaller"}
    a["sinyaller"] = model.get("sinyaller") or kural.get("sinyaller") or []
    return a


def tutarlilik(a: dict, metin: str) -> dict:
    """Küçük modelin bilinen hatalarını metne bakarak düzeltir."""
    a = dict(a)
    if a.get("tramer_tutari"):
        a["hasar_kaydi"] = True
    t = _kucuk(metin)
    boyali = list(a.get("boyali_parcalar") or [])
    tasinan = [p for p in boyali if re.search(re.escape(_kucuk(p)) + r"\s+(?:\w+\s+)?lokal", t)]
    if tasinan:
        a["boyali_parcalar"] = [p for p in boyali if p not in tasinan]
        a["lokal_boyali_parcalar"] = list(a.get("lokal_boyali_parcalar") or []) + tasinan
    return a


def ilan_no(url: str) -> str | None:
    m = re.search(r"(\d{6,})(?:/detay)?/?(?:[?#].*)?$", url)
    return m.group(1) if m else None


def analiz_et(session: Session, ilan: Ilan, metin: str, simdi: datetime | None = None) -> IlanDetayi:
    simdi = simdi or datetime.now(timezone.utc)
    temiz = temizle(metin)
    ozet = hashlib.sha256(temiz.encode()).hexdigest()
    d = session.get(IlanDetayi, ilan.id)
    if d is not None and d.metin_ozeti == ozet and d.durum == "tamam":
        return d
    kural = kural_cikar(temiz)
    ilan_id = ilan.id
    session.commit()  # model saniyeler sürebilir: beklerken veritabanı işlemi açık kalmasın
    try:
        alanlar = tutarlilik(birlestir(kural, ollama_cikar(temiz)), temiz)
        kaynak, durum, hata = f"ollama:{ayarlar.ollama_model}", "tamam", None
    except Exception as e:  # Ollama kapalı, zaman aşımı, geçersiz JSON...
        alanlar, kaynak, durum, hata = kural, "kural", "hata", f"Ollama: {type(e).__name__}: {str(e)[:200]}"
    d = session.get(IlanDetayi, ilan_id)
    if d is None:
        d = IlanDetayi(ilan_id=ilan_id)
        session.add(d)
    d.metin_ozeti, d.alanlar, d.kaynak, d.durum, d.hata, d.zaman = ozet, alanlar, kaynak, durum, hata, simdi
    session.flush()
    hasar.guncelle(session, session.get(Ilan, ilan_id))
    return d
