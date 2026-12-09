"""Tramer ve ekspertiz raporu yorumlama.

Kullanıcı kendi aldığı tramer sorgu sonucunu ya da ekspertiz raporu metnini yapıştırır.
Plaka, şasi no, telefon ve e-posta temizlenir; ham metin saklanmaz. Alanlar yerel modelle
(Ollama) çıkarılır, model yoksa basit kurallarla; yorumlar kurallarla üretilir.
"""
import hashlib
import json
import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import aciklama
from app.config import ayarlar
from app.models import Ilan, RaporAnalizi

EN_UZUN = 20000
DURUMLAR = ["orijinal", "boyali", "lokal_boyali", "degisen", "sokulup_takilmis"]
DURUM_ADI = {"orijinal": "orijinal", "boyali": "boyalı", "lokal_boyali": "lokal boyalı",
             "degisen": "değişen", "sokulup_takilmis": "söküp takılmış"}
YAPISAL = ["tavan", "şasi", "podye", "havuz", "direk", "marşpiyel"]
PARCALAR = [
    "sol ön çamurluk", "sağ ön çamurluk", "sol arka çamurluk", "sağ arka çamurluk",
    "sol ön kapı", "sağ ön kapı", "sol arka kapı", "sağ arka kapı", "sol ön direk", "sağ ön direk",
    "sol marşpiyel", "sağ marşpiyel", "bagaj kapağı", "bagaj havuzu", "ön tampon", "arka tampon",
    "kaput", "tavan", "şasi", "podye",
]

_PLAKA = re.compile(r"\b\d{2} ?(?!TL\b)[A-ZÇĞİÖŞÜ]{1,3} ?\d{2,4}\b")
_SASI = re.compile(r"\b(?=[A-HJ-NPR-Z0-9]*\d)(?=[A-HJ-NPR-Z0-9]*[A-Z])[A-HJ-NPR-Z0-9]{17}\b")
_TUTAR = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,2})?\s*(?:tl|₺)")
_KM = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d{4,7})\s*km")


def temizle(metin: str) -> str:
    t = _SASI.sub("[şasi]", _PLAKA.sub("[plaka]", metin))
    t = aciklama._EPOSTA.sub("[e-posta]", t)
    t = aciklama._TELEFON.sub(lambda m: "[telefon]" if sum(c.isdigit() for c in m.group()) >= 10 else m.group(), t)
    return re.sub(r"[ \t]+", " ", t).strip()[:EN_UZUN]


def _bos() -> dict:
    return {"kayitlar": [], "toplam_tramer": None, "parcalar": [], "km": None, "agir_hasar": None, "notlar": []}


def _durum(parca_metni: str) -> str | None:
    for anahtar, d in (("lokal", "lokal_boyali"), ("değiş", "degisen"), ("sök", "sokulup_takilmis"),
                       ("boya", "boyali"), ("orijinal", "orijinal")):
        if anahtar in parca_metni:
            return d
    return None


def kural_cikar(tur: str, metin: str) -> dict:
    a = _bos()
    k = aciklama._kucuk(metin)
    if tur == "tramer":
        tutarlar = [int(m.group(1).replace(".", "")) for m in _TUTAR.finditer(k)]
        a["kayitlar"] = [{"tarih": None, "tutar": t} for t in tutarlar]
        a["toplam_tramer"] = sum(tutarlar) if tutarlar else None
    else:
        for parca_satiri in re.split(r"[\n;]", k):
            for p in PARCALAR:
                if p in parca_satiri and (d := _durum(parca_satiri.replace(p, ""))):
                    a["parcalar"].append({"parca": p, "durum": d})
                    break
    if m := _KM.search(k):
        a["km"] = int(m.group(1).replace(".", ""))
    if re.search(r"ağır hasar\w*\s*(kaydı\s*)?(yok|bulunma)", k):
        a["agir_hasar"] = False
    elif "ağır hasar" in k:
        a["agir_hasar"] = True
    return a


SEMA = {
    "type": "object",
    "properties": {
        "kayitlar": {"type": "array", "items": {"type": "object", "properties": {
            "tarih": {"type": ["string", "null"]}, "tutar": {"type": "integer"}}, "required": ["tarih", "tutar"]}},
        "toplam_tramer": {"type": ["integer", "null"]},
        "parcalar": {"type": "array", "items": {"type": "object", "properties": {
            "parca": {"type": "string"}, "durum": {"type": "string", "enum": DURUMLAR}}, "required": ["parca", "durum"]}},
        "km": {"type": ["integer", "null"]},
        "agir_hasar": {"type": ["boolean", "null"]},
        "notlar": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["kayitlar", "toplam_tramer", "parcalar", "km", "agir_hasar", "notlar"],
}

SISTEM = """Türkiye'de alınmış bir araç tramer (hasar kaydı) sorgu sonucunu ya da ekspertiz raporunu okuyorsun. Kurallar:
- Yalnızca metinde açıkça yazanı çıkar; yoksa null ya da boş liste.
- kayitlar: her hasar kaydı için tarih (YYYY-AA-GG) ve TL tutarı (kuruşsuz tam sayı).
- toplam_tramer: kayıtların toplamı (TL).
- parcalar: ekspertizdeki her parça ve durumu: orijinal, boyali, lokal_boyali, degisen, sokulup_takilmis. Parça adını küçük harfle yaz (ör. "sol ön çamurluk").
- km: raporda yazan kilometre.
- agir_hasar: ağır hasar kaydı var mı.
- notlar: motor, şanzıman, alt takım, fren gibi önemli bulgular, en fazla 5 kısa madde."""


def _dogrula(ham: dict) -> dict:
    a = _bos()
    for k in ham.get("kayitlar") or []:
        if isinstance(k, dict) and isinstance(k.get("tutar"), int) and k["tutar"] > 0:
            tarih = str(k.get("tarih") or "").strip()[:10]
            a["kayitlar"].append({"tarih": tarih if tarih and tarih.lower() != "null" else None, "tutar": k["tutar"]})
    a["kayitlar"] = a["kayitlar"][:30]
    t = ham.get("toplam_tramer")
    a["toplam_tramer"] = t if isinstance(t, int) and t > 0 else (sum(k["tutar"] for k in a["kayitlar"]) or None)
    for p in ham.get("parcalar") or []:
        if isinstance(p, dict) and p.get("durum") in DURUMLAR and str(p.get("parca", "")).strip():
            a["parcalar"].append({"parca": aciklama._kucuk(str(p["parca"]).strip())[:60], "durum": p["durum"]})
    a["parcalar"] = a["parcalar"][:40]
    km = ham.get("km")
    a["km"] = km if isinstance(km, int) and 0 < km < 3_000_000 else None
    a["agir_hasar"] = ham.get("agir_hasar") if isinstance(ham.get("agir_hasar"), bool) else None
    a["notlar"] = [str(n).strip()[:150] for n in (ham.get("notlar") or []) if str(n).strip()][:5]
    return a


def ollama_cikar(metin: str) -> dict:
    with aciklama.ollama_istemcisi() as c:
        r = c.post(f"{ayarlar.ollama_url.rstrip('/')}/api/chat", json={
            "model": ayarlar.ollama_model,
            "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": metin}],
            "format": SEMA, "stream": False, "options": {"temperature": 0},
        })
        r.raise_for_status()
        ham = json.loads(r.json()["message"]["content"])
    if not isinstance(ham, dict):
        raise ValueError("model nesne döndürmedi")
    return _dogrula(ham)


def _birlestir(kural: dict, model: dict) -> dict:
    a = dict(kural)
    for k, v in model.items():
        if v not in (None, []):
            a[k] = v
    return a


def _bin(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def yorumla(a: dict, ilan: Ilan) -> list[str]:
    y: list[str] = []
    if a.get("agir_hasar"):
        y.append("Ağır hasar kaydı var: sigorta ve ikinci el değeri ciddi etkilenir; önerilmez.")
    t = a.get("toplam_tramer")
    if t:
        oran = t / ilan.son_fiyat * 100 if ilan.son_fiyat else 0
        derece = "düşük" if oran < 5 else "orta; onarımın kalitesini ekspertizde kontrol ettirin" if oran < 15 \
            else "yüksek; ciddi kaza olabilir, parça listesini ve fotoğrafları isteyin"
        y.append(f"Toplam tramer {_bin(t)} TL, ilan fiyatının %{oran:.0f}'i: {derece}.")
    if len(a.get("kayitlar") or []) >= 3:
        y.append(f"{len(a['kayitlar'])} ayrı hasar kaydı var: araç sık kaza yapmış.")
    parcalar = a.get("parcalar") or []
    yapisal = [p for p in parcalar if p["durum"] != "orijinal" and any(s in p["parca"] for s in YAPISAL)]
    # Boyalı marşpiyel çoğu zaman taş darbesidir; değişmediyse ciddi sayılmaz.
    marspiyel_boya = [p for p in yapisal if "marşpiyel" in p["parca"] and p["durum"] in ("boyali", "lokal_boyali")]
    yapisal = [p for p in yapisal if p not in marspiyel_boya]
    if marspiyel_boya:
        adlar = ", ".join(p["parca"] for p in marspiyel_boya)
        y.append(f"{adlar[:1].upper()}{adlar[1:]} boyalı: taş darbesi de olabilir, kaza da; "
                 "aracı lifte kaldırıp alttan kontrol ettirin.")
    if yapisal:
        liste = ", ".join(f"{p['parca']} ({DURUM_ADI[p['durum']]})" for p in yapisal)
        y.append(f"Yapısal parça işlem görmüş: {liste}. Ciddi kaza belirtisi; uzak durmanız ya da uzman görüşü "
                 "almanız önerilir.")
    for d, ad in (("degisen", "değişen"), ("boyali", "boyalı"), ("lokal_boyali", "lokal boyalı")):
        ps = [p["parca"] for p in parcalar if p["durum"] == d]
        if ps:
            y.append(f"{len(ps)} parça {ad}: {', '.join(ps)}.")
    km = a.get("km")
    if km and ilan.km and abs(km - ilan.km) > max(5000, ilan.km * 0.05):
        y.append(f"Rapordaki km ({_bin(km)}) ilandaki km'den ({_bin(ilan.km)}) farklı: satıcıya sorun, "
                 "km düşürme olabilir.")
    y.extend(f"Rapor notu: {n}" for n in a.get("notlar") or [])
    if not y:
        y.append("Raporda olumsuz bir bulgu çıkarılamadı; yine de parça listesini kendiniz kontrol edin.")
    return y


def analiz_et(session: Session, ilan: Ilan, tur: str, metin: str, simdi: datetime | None = None) -> RaporAnalizi:
    simdi = simdi or datetime.now(timezone.utc)
    temiz = temizle(metin)
    ozet = hashlib.sha256(temiz.encode()).hexdigest()
    onceki = session.scalar(select(RaporAnalizi).where(
        RaporAnalizi.ilan_id == ilan.id, RaporAnalizi.tur == tur, RaporAnalizi.metin_ozeti == ozet)
        .order_by((RaporAnalizi.durum == "tamam").desc(), RaporAnalizi.id).limit(1))
    if onceki and onceki.durum == "tamam":
        return onceki
    onceki_id, ilan_id = (onceki.id if onceki else None), ilan.id
    kural = kural_cikar(tur, temiz)
    session.commit()  # model beklerken veritabanı işlemi açık kalmasın
    try:
        alanlar, kaynak, durum, hata = _birlestir(kural, ollama_cikar(temiz)), f"ollama:{ayarlar.ollama_model}", "tamam", None
    except Exception as e:  # Ollama kapalı ya da bozuk yanıt: kural sonucu kalır
        alanlar, kaynak, durum, hata = kural, "kural", "hata", str(e)[:300]
    r = session.get(RaporAnalizi, onceki_id) if onceki_id else None  # başarısız deneme yinelenmesin, güncellensin
    if r is None:
        r = RaporAnalizi(ilan_id=ilan_id, tur=tur, metin_ozeti=ozet)
        session.add(r)
    r.alanlar, r.kaynak, r.durum, r.hata, r.zaman = alanlar, kaynak, durum, hata, simdi
    session.flush()
    return r
