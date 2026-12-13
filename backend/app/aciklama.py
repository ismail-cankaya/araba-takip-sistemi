"""İlan açıklamasından hasar, tramer, boya/değişen ve satış sinyallerini çıkarma.

Önce kural tabanlı çıkarım yapılır, sonra yerel Ollama modeli JSON şemasıyla sorulur. Tramer, hasar kaydı ve
ağır hasarda kural esastır; model yalnızca metinde doğrulanabilen değerle tamamlar. Modelin boş parça listesi
"parça yok" sayılmaz: bunu yalnızca açıklamadaki açık bir genel beyan ("boyasız", "değişen yok") söyleyebilir.
Modelin parçaları ancak metinde alıntıyla doğrulanırsa alınır; alıntılı bulgular `bulgular` modülündedir.

Açıklamanın ham (orijinal, hiç değiştirilmemiş) metni `aciklama_surumleri` tablosunda saklanır; satıcı metni
değiştirirse yeni bir sürüm açılır. Modele, özete ve alıntılara yalnızca telefon ve e-postası temizlenmiş metin gider.
Ham metin buluta (ai.py) hiçbir zaman gönderilmez.
"""
import hashlib
import json
import re
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import hasar
from app.config import ayarlar
from app.models import AciklamaSurumu, Ilan, IlanDetayi

EN_UZUN = 6000
EN_UZUN_HAM = 20000
# 2: boş liste yalnızca açık beyandan gelir; tramer/hasar kaydı/ağır hasar kuraldan. Eski sürümün bu alanları
# güvenilmez (hasar.aciklama_girdisi) ve aynı metin yeniden geldiğinde analiz tekrarlanır.
# 3: kuralla bulunan parçalar, alıntıyla doğrulanan model parçaları ve alıntılı bulgular (IlanDetayi.bulgular).
SURUM = 3
BOOL_ALANLAR = ["hasar_kaydi", "agir_hasar", "ekspertiz_var", "takas", "acil", "pazarlik"]
LISTE_ALANLAR = ["boyali_parcalar", "lokal_boyali_parcalar", "degisen_parcalar"]
PARCA_ALANI = {"boyali": "boyali_parcalar", "lokal_boyali": "lokal_boyali_parcalar", "degisen": "degisen_parcalar"}
ALANLAR = ["hasar_kaydi", "tramer_tutari", "agir_hasar", *LISTE_ALANLAR,
           "ekspertiz_var", "takas", "acil", "pazarlik", "sinyaller"]

_TELEFON = re.compile(r"\+?\d[\d\s().-]{8,}\d")
_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_SAYI = r"(\d{1,3}(?:[.\s]\d{3})+|\d+(?:,\d+)?)"
_PARA = r"\s*(bin)?\s*(tl\b|₺|lira)?"
_TRAMER_ONCE = re.compile(_SAYI + r"\s*(bin)?\s*(tl\b|₺|lira)?\s*(?:l[ıi]k\s*)?(?:tramer|hasar kayd)")
# "hasar kaydı sadece 1.522 TL", "hasar kaydı yeni kayıtlı 45000 bin tl vardır", "tramer kaydı 2 adet toplam 5.000"
_DOLGU = (r"(?:\s*(?:[:=]|(?:sadece|yaln[ıi]zca|yaln[ıi]z|toplam|yeni|kay[ıi]tl[ıi]|kayd[ıi]\w*|tutar[ıi]\w*|var|mevcut|"
          r"olarak|yakla[şs][ıi]k|\d+\s*adet)\b))*")
_TRAMER_SONRA = re.compile(r"(?:tramer|hasar kayd[ıi])\w*" + _DOLGU + r"\s*" + _SAYI + _PARA)
_EK_TUTAR = re.compile(r"\s*(?:ve|\+|,|ile)\s*" + _SAYI + _PARA)
# Genel beyanın parçaya ya da mekaniğe ait olduğunu gösteren önceki sözcükler ("şase podye hatasız", "kaput boyasız")
_KISMI = re.compile(r"motor|şanz|mekanik|olarak|yürüyen|aksam|şase|şasi|podye|havuz|direk|kaput|tavan|bagaj|bağaj|"
                    r"kap[ıi]|çamurluk|tampon|marşpiyel|panel|ön$|arka$|sağ$|sol$|iç$|dış$")
_BEYAN_SOZ = {"hatasız", "boyasız", "değişensiz", "tramersiz", "ve", "orjinal", "orijinal", "aracımız", "aracım",
              "araç", "aracımızda"}
_BOYA_ANLATIMI = re.compile(r"\bboyal[ıi]|\bboya\s*(?:\d+|bir|iki|üç|dört|beş)\s*parça|\d+\s*parça\s*boya|lokal boya|"
                            r"boya(?:s[ıi])? (?:var|mevcut)|\bboyand")
_DEGISEN_ANLATIMI = re.compile(r"değişen\s*(?:parça\s*)?[:=-]|\bdeğişmiş|\d+\s*parça\s*değiş|değişen\s*(?:\d|bir|iki)|"
                               r"(?:kap[ıi]|çamurluk|kaput|tavan|bagaj|tampon)\w*\s+(?:\w+\s+)?değiş")


def temizle_satirli(metin: str) -> str:
    """Telefon ve e-postaları siler, satır içi boşlukları sadeleştirir; satır sonlarını korur (alıntılar için)."""
    def telefon_mu(m: re.Match) -> str:
        return "[telefon]" if sum(c.isdigit() for c in m.group()) >= 10 else m.group()

    t = _EPOSTA.sub("[e-posta]", metin[:EN_UZUN_HAM])
    t = _TELEFON.sub(telefon_mu, t)
    satirlar = [re.sub(r"[^\S\n]+", " ", s).strip() for s in t.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(satirlar)).strip()


def temizle(metin: str) -> str:
    """Telefon ve e-postaları siler, boşlukları sadeleştirir, uzunluğu sınırlar (modele giden metin)."""
    return re.sub(r"\s+", " ", temizle_satirli(metin)).strip()[:EN_UZUN]


def _kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _sayi(deger: str, bin_: str | None) -> int:
    n = float(re.sub(r"[.\s]", "", deger).replace(",", "."))
    return int(n * 1000 if bin_ and n < 1000 else n)  # "45000 bin tl" = 45000


def _tramer(t: str) -> int | None:
    e = tramer_eslesme(t)
    return e[0] if e else None


def tramer_eslesme(t: str) -> tuple[int, int, int] | None:
    """Açıklamadaki tramer tutarı ve metindeki yeri (tutar, başlangıç, bitiş); ardışık tutarlar ("352₺ ve 754₺")
    toplanır. Para birimi ya da "bin" yoksa sayı ancak 500 ve üstüyse tutar sayılır ("tramer kaydı var 2 airbag")."""
    for desen in (_TRAMER_ONCE, _TRAMER_SONRA):
        for m in desen.finditer(t):
            n = _sayi(m.group(1), m.group(2))
            if not (m.group(2) or m.group(3)) and (n < 500 or desen is _TRAMER_ONCE):  # "2015 tramer..." yıl olabilir
                continue
            toplam, son = n, m.end()
            while (ek := _EK_TUTAR.match(t, son)) and (ek.group(2) or ek.group(3)):
                toplam, son = toplam + _sayi(ek.group(1), ek.group(2)), ek.end()
            return toplam, m.start(), son
    return None


def _genel_beyan(t: str, desen: str) -> bool:
    return genel_beyan_eslesme(t, desen) is not None


def genel_beyan_eslesme(t: str, desen: str) -> re.Match | None:
    """`desen`in araç geneli için söylendiği ilk yer: önceki iki sözcük (beyan sözcükleri atlanarak) bir parçayı ya
    da mekaniği anlatıyorsa ("şase podye hatasız", "motor şanzıman hatasız") genel beyan değildir."""
    for m in re.finditer(desen, t):
        onceki = re.split(r"[.!?\n;]", t[:m.start()])[-1]
        sozcukler = [w for w in re.findall(r"[\wçğıöşü]+", onceki) if w not in _BEYAN_SOZ][-2:]
        if not any(_KISMI.search(w) for w in sozcukler):
            return m
    return None


def _ara(desen: str, metin: str) -> bool:
    return re.search(desen, metin) is not None


def kural_cikar(metin: str) -> dict:
    t = _kucuk(metin)
    a: dict = {k: None for k in ALANLAR}
    a["sinyaller"] = []

    a["tramer_tutari"] = _tramer(t)
    if _ara(r"tramersiz|(?<!ağır )(?:tramer|hasar) kayd[ıi]\s*(?:yok|bulunmam)|(?<!ağır )hasar kay[ıi]ts[ıi]z|tramer yok", t) \
            and not a["tramer_tutari"]:
        a["hasar_kaydi"] = False
    elif a["tramer_tutari"] or _ara(r"(?:tramer|hasar) kayd[ıi] (?:var|mevcut)|tramerli", t):
        a["hasar_kaydi"] = True

    if _ara(r"ağır hasars[ıi]z|ağır hasar (?:kayd[ıi] )?yok|ağır hasar kay[ıi]tl[ıi] değil", t):
        a["agir_hasar"] = False
    elif _ara(r"ağır hasar kay[ıi]tl[ıi]|ağır hasarl[ıi]", t):
        a["agir_hasar"] = True

    # Genel beyan ancak metin aynı konuda hasar anlatmıyorsa geçerlidir ("BOYA 4 PARÇA ... HATASIZ BOYASIZ")
    hatasiz = _genel_beyan(t, r"\bhatas[ıi]z")
    if (hatasiz or _genel_beyan(t, r"\bboyas[ıi]z")) and not _BOYA_ANLATIMI.search(t):
        a["boyali_parcalar"] = a["lokal_boyali_parcalar"] = []
    if (hatasiz or _genel_beyan(t, r"\bdeğişens[ıi]z|değişen(?:i| parça)? (?:yok|bulunmamaktadır)")) \
            and not _DEGISEN_ANLATIMI.search(t):
        a["degisen_parcalar"] = []
    from app import bulgular  # döngüsel içe aktarmayı önlemek için burada
    for ad, durum, _, _ in bulgular.parca_bul(metin):
        alan = PARCA_ALANI[durum]
        a[alan] = (a[alan] or []) + ([ad] if ad not in (a[alan] or []) else [])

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


def _ascii(metin: str) -> str:
    return _kucuk(metin).translate(str.maketrans("çğıöşü", "cgiosu"))


def _tekil(adlar: list[str]) -> list[str]:
    """Aynı standart parçayı (ya da aynı adı) bir kez bırakır; ilk gelen kalır."""
    sonuc, gorulen = [], set()
    for ad in adlar:
        k = hasar.parca_anahtari(ad) or _kucuk(ad).strip()
        if k not in gorulen:
            gorulen.add(k)
            sonuc.append(ad)
    return sonuc


def birlestir(kural: dict, model: dict, metin: str) -> dict:
    """Kural ve model çıkarımlarını birleştirir.

    Tramer, hasar kaydı ve ağır hasarda kural esastır: model "yok" diyerek bilgi ekleyemez, bir tutarı ancak metinde
    geçiyorsa verebilir. Parça listelerinde modelin parçası ancak parça ile durum sözcüğü aynı cümlede geçiyorsa alınır
    (bulgular.parca_alintisi) ve kuralın bulduklarıyla birleşir; ikisi de boşsa kuralın değeri (açık beyandan gelen
    boş liste ya da None = bilinmiyor) kalır.
    """
    from app import bulgular
    t = _kucuk(metin)
    rakamlar = re.sub(r"\D", "", metin)
    a = {k: model.get(k) if model.get(k) is not None else kural.get(k) for k in ["ekspertiz_var", "takas", "acil", "pazarlik"]}
    tramer = kural.get("tramer_tutari")
    mt = model.get("tramer_tutari")
    if tramer is None and mt and str(mt) in rakamlar and re.search(r"tramer|hasar kayd", t):
        tramer = mt
    a["tramer_tutari"] = tramer
    if kural.get("hasar_kaydi") is not None:
        a["hasar_kaydi"] = kural["hasar_kaydi"]
    else:
        a["hasar_kaydi"] = True if tramer or model.get("hasar_kaydi") is True else None
    agir = kural.get("agir_hasar")
    a["agir_hasar"] = agir if agir is not None else (True if model.get("agir_hasar") is True and "ağır hasar" in t else None)
    for durum, k in PARCA_ALANI.items():
        dogrulanan = [p for p in model.get(k) or [] if bulgular.parca_alintisi(metin, p, durum) is not None]
        a[k] = _tekil(dogrulanan + list(kural.get(k) or [])) or kural.get(k)
    a["sinyaller"] = model.get("sinyaller") or kural.get("sinyaller") or []
    a["surum"] = SURUM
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


OZET_SISTEM = (
    "İkinci el araç ilanının açıklamasını alıcı için Türkçe, en çok 3 kısa cümleyle özetle. Yalnızca metinde yazanı "
    "kullan, tahmin ve yorum ekleme; metindeki terimleri (değişen, boyalı, lokal boyalı, dizel) değiştirmeden kullan. Hasar, tramer, boya/değişen, kullanım geçmişi (taksi, ticari, kiralık), mekanik "
    "durum, bakım ve satış koşullarını öne al. Kişi adı, telefon, adres yazma; bayi reklamı ve kredi koşullarını atla.")


def ozet_uret(temiz: str) -> str:
    """Açıklamanın yapay zekâ özeti (yerel model). Geçersiz yanıtta ValueError."""
    with ollama_istemcisi() as c:
        r = c.post(f"{ayarlar.ollama_url.rstrip('/')}/api/chat", json={
            "model": ayarlar.ollama_model, "stream": False,
            "options": {"temperature": 0, "num_predict": 220},
            "messages": [{"role": "system", "content": OZET_SISTEM}, {"role": "user", "content": temiz}],
        })
        r.raise_for_status()
        icerik = str(r.json()["message"]["content"]).strip()
    if len(icerik) < 20 or icerik.startswith(("{", "[")):
        raise ValueError("model geçerli bir özet döndürmedi")
    return temizle(icerik)[:600]


def ham_kaydet(session: Session, ilan_id: int, metin: str, simdi: datetime) -> int:
    """Açıklamanın ham halini saklar; aynı metin yeniden gelirse yalnızca son görülme güncellenir. Sürüm id'si döner."""
    ham = metin[:EN_UZUN_HAM]
    ozet = hashlib.sha256(ham.encode()).hexdigest()
    k = session.scalar(select(AciklamaSurumu).where(AciklamaSurumu.ilan_id == ilan_id,
                                                    AciklamaSurumu.metin_ozeti == ozet))
    if k is None:
        k = AciklamaSurumu(ilan_id=ilan_id, metin_ozeti=ozet, ham_metin=ham, ilk_gorulme=simdi, son_gorulme=simdi)
        session.add(k)
    else:
        k.son_gorulme = simdi
    session.flush()
    return k.id


def aciklama_bilgisi(session: Session, ilan_id: int) -> dict | None:
    """API için açıklama: analiz, alıntılı bulgular, en son görülen ham metin ve yapay zekâ özeti."""
    d = session.get(IlanDetayi, ilan_id)
    surumler = list(session.scalars(select(AciklamaSurumu).where(AciklamaSurumu.ilan_id == ilan_id)
                                    .order_by(AciklamaSurumu.son_gorulme.desc(), AciklamaSurumu.id.desc())))
    if d is None and not surumler:
        return None
    son = surumler[0] if surumler else None
    return {"durum": d.durum if d else "bekliyor", "kaynak": d.kaynak if d else "", "alanlar": d.alanlar if d else {},
            "hata": d.hata if d else None, "zaman": d.zaman if d else son.son_gorulme,
            "bulgular": (d.bulgular or []) if d else [], "ozet": son.ai_ozet if son else None,
            "ozet_kaynak": son.ai_ozet_kaynak if son else None, "ham_metin": son.ham_metin if son else None,
            "surum_sayisi": len(surumler)}


def analiz_et(session: Session, ilan: Ilan, metin: str, simdi: datetime | None = None) -> IlanDetayi:
    """Ham metni saklar, açıklamayı analiz eder (alanlar + alıntılı bulgular) ve yapay zekâ özetini üretir.
    Aynı metin ve güncel sürüm için analiz tekrarlanmaz; özet eksikse yalnızca özet üretilir."""
    from app import bulgular
    simdi = simdi or datetime.now(timezone.utc)
    ilan_id = ilan.id
    surum_id = ham_kaydet(session, ilan_id, metin, simdi)
    temiz = temizle(metin)
    ozet = hashlib.sha256(temiz.encode()).hexdigest()
    d = session.get(IlanDetayi, ilan_id)
    guncel = (d is not None and d.metin_ozeti == ozet and d.durum == "tamam"
              and (d.alanlar or {}).get("surum") == SURUM)
    ozet_var = session.get(AciklamaSurumu, surum_id).ai_ozet is not None
    if guncel and ozet_var:
        return d
    kural = kural_cikar(temiz)
    session.commit()  # model saniyeler sürebilir: beklerken veritabanı işlemi açık kalmasın
    model_calisti = guncel
    if not guncel:
        try:
            alanlar = tutarlilik(birlestir(kural, ollama_cikar(temiz), temiz), temiz)
            kaynak, durum, hata = f"ollama:{ayarlar.ollama_model}", "tamam", None
            model_calisti = True
        except Exception as e:  # Ollama kapalı, zaman aşımı, geçersiz JSON...
            alanlar, kaynak, durum, hata = ({**kural, "surum": SURUM}, "kural", "hata",
                                             f"Ollama: {type(e).__name__}: {str(e)[:200]}")
        bulgu = bulgular.cikar(temizle_satirli(metin), alanlar,
                               model_sor=bulgular.ollama_sor if model_calisti else None)
    ai_ozet = None
    if not ozet_var and model_calisti:
        try:
            ai_ozet = ozet_uret(temiz)
        except Exception:  # özet olmadan da analiz geçerli; bir sonraki taramada yeniden denenir
            ai_ozet = None
    if ai_ozet:
        k = session.get(AciklamaSurumu, surum_id)
        k.ai_ozet, k.ai_ozet_kaynak, k.ai_ozet_zamani = ai_ozet, f"ollama:{ayarlar.ollama_model}", simdi
    if not guncel:
        d = session.get(IlanDetayi, ilan_id)
        if d is None:
            d = IlanDetayi(ilan_id=ilan_id)
            session.add(d)
        d.metin_ozeti, d.alanlar, d.kaynak, d.durum, d.hata, d.zaman = ozet, alanlar, kaynak, durum, hata, simdi
        d.bulgular = bulgu
        session.flush()
        hasar.guncelle(session, session.get(Ilan, ilan_id))
    session.flush()
    return session.get(IlanDetayi, ilan_id)
