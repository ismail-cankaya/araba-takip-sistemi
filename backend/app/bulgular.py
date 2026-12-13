"""Açıklamadan alıntılı risk bulguları.

Her bulgu `{tur, deger, alinti, yontem, guven, ton}` biçimindedir. Bulguları kurallar bulur ve alıntıyı metindeki
yerinden keser; bu yüzden alıntı metinde birebir geçer (yalnızca kişi adları "[ad]" ile örtülür), en çok 120 karakterdir.
Model yalnızca dar sorularda kullanılır: kuralın karar veremediği kullanım (taksi/ticari/kiralık) cümleleri ve
açıklama modelinin bulduğu parçalar. Modelin her bulgusu, metinde birebir bulunan bir alıntıyla doğrulanmazsa atılır.

Alıntılar telefon ve e-postası temizlenmiş metinden alınır (aciklama.temizle_satirli).
"""
import json
import re
from collections.abc import Callable

from app import aciklama, hasar

EN_UZUN_ALINTI = 120
EN_COK_MODEL_SORUSU = 3

# Cümle sınırı: sayı içindeki nokta ("1.522") sınır değildir
_SINIR = re.compile(r"(?<!\d)\.(?!\d)|[!?\n;]|\.(?=\s)")
_AD = re.compile(r"\b[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü]+\s+(?=(?i:bey|hanım|hanim|abi|usta)\b)")


def _kucuk(metin: str) -> str:
    return aciklama._kucuk(metin)


def _cumleler(metin: str) -> list[tuple[int, int]]:
    """Cümlelerin (başlangıç, bitiş) aralıkları."""
    sonuc, bas = [], 0
    for m in _SINIR.finditer(metin):
        if m.start() > bas:
            sonuc.append((bas, m.start()))
        bas = m.end()
    if bas < len(metin):
        sonuc.append((bas, len(metin)))
    return sonuc


def alinti(metin: str, bas: int, son: int) -> str:
    """[bas, son) eşleşmesinin geçtiği cümle; 120 karakteri aşarsa eşleşmenin çevresinden sözcük sınırında kesilir."""
    c_bas, c_son = next(((b, s) for b, s in _cumleler(metin) if b <= bas < s), (bas, son))
    c_son = max(c_son, min(son, len(metin)))
    if c_son - c_bas > EN_UZUN_ALINTI:
        orta = (bas + son) // 2
        c_bas = max(c_bas, min(orta - EN_UZUN_ALINTI // 2, c_son - EN_UZUN_ALINTI))
        c_son = min(c_son, c_bas + EN_UZUN_ALINTI)
        if c_bas > 0 and not metin[c_bas - 1].isspace():
            c_bas = metin.find(" ", c_bas, bas) + 1 or c_bas
        if c_son < len(metin) and not metin[c_son].isspace():
            c_son = metin.rfind(" ", son, c_son) if metin.rfind(" ", son, c_son) > 0 else c_son
    parca = re.sub(r"\s+", " ", metin[c_bas:c_son]).strip(" ,:-")
    return _AD.sub("[ad] ", parca)[:EN_UZUN_ALINTI]


def _bulgu(tur, deger, metin, bas, son, ton, yontem="kural", guven="yuksek") -> dict:
    return {"tur": tur, "deger": deger, "alinti": alinti(metin, bas, son), "yontem": yontem, "guven": guven, "ton": ton}


# --- parçalar ---
_DURUM = re.compile(r"\b(lokal boyal[ıi]\w*|boyal[ıi]\w*|boyanm[ıi]ş\w*|değişen\w*|değişmiş\w*|değişti\w*|"
                    r"değiştirilmiş\w*|değişik\w*)")
_OLUMSUZ = re.compile(r"\s*(?:parça\w*\s*)?(?:yok|bulunm|değil|olmayan)")
_LISTE_ONU = re.compile(r"\s*(?:parça\w*)?\s*[:=-]\s*")
_PARCA_BASI = re.compile(r"^(?:sol|sağ|ön|arka|kaput|tavan|bagaj|bağaj|kap[ıi]|kapa|çam|tampon|direk|marşpiyel|podye|"
                         r"şas|panel|tüm|komple|motor kaput)")
_AYIRAC = re.compile(r",|\bve\b|&|/|\+")


def _durum_adi(soz: str) -> str:
    return "lokal_boyali" if soz.startswith("lokal") else "boyali" if soz.startswith("boya") else "degisen"


def _parca_adlari(parca: str) -> list[str]:
    """"sol ön kapı ve sağ arka çamurluk" -> ["sol ön kapı", "sağ arka çamurluk"]; kaporta olmayanlar atılır."""
    adlar = []
    for oge in _AYIRAC.split(parca):
        sozcukler = re.findall(r"[\wçğıöşü]+", oge)[-4:]
        bas = next((i for i, w in enumerate(sozcukler) if _PARCA_BASI.search(w)), None)
        if bas is None:
            continue
        ad = " ".join(sozcukler[bas:])
        if hasar.KAPORTA.search(ad):
            adlar.append(ad)
    return adlar


def parca_bul(metin: str) -> list[tuple[str, str, int, int]]:
    """Kuralla bulunan parçalar: (ad, durum, başlangıç, bitiş). "X değişen" ya da "değişen parçalar: X, Y"."""
    t = _kucuk(metin)
    sonuc = []
    for c_bas, c_son in _cumleler(t):
        onceki_son = c_bas
        for m in _DURUM.finditer(t, c_bas, c_son):
            if _OLUMSUZ.match(t, m.end()):
                onceki_son = m.end()
                continue
            durum = _durum_adi(m.group(1))
            liste = _LISTE_ONU.match(t, m.end(), c_son)
            if liste and liste.end() > m.end():
                bas, son = liste.end(), c_son
            else:
                bas, son = onceki_son, m.start()
            for ad in _parca_adlari(t[bas:son]):
                sonuc.append((ad, durum, min(bas, m.start()), max(son, m.end())))
            onceki_son = m.end()
    return sonuc


_DURUM_KOKU = {"boyali": r"boya|lokal", "lokal_boyali": r"lokal|boya", "degisen": r"değiş"}


def _bolumler(t: str) -> list[tuple[int, int]]:
    """Cümlelerin virgül ve "ve"siz bölümleri: "sol ön kapı ve sağ arka çamurluk değişen, kaput lokal boyalı"
    iki bölümdür. Bir durum sözcüğü yalnızca kendi bölümündeki parçaları anlatır."""
    sonuc = []
    for c_bas, c_son in _cumleler(t):
        bas = c_bas
        for m in re.finditer(r",", t[c_bas:c_son]):
            sonuc.append((bas, c_bas + m.start()))
            bas = c_bas + m.end()
        sonuc.append((bas, c_son))
    return sonuc


def parca_alintisi(metin: str, ad: str, durum: str) -> str | None:
    """Modelin bulduğu parçayı doğrular: parçanın kök sözcüğü ile durum sözcüğü aynı bölümde geçmeli ve kurallar o
    parçaya başka bir durum vermemiş olmalı. Doğrulanırsa alıntı, yoksa None."""
    t, ta = _kucuk(metin), aciklama._ascii(metin)
    if not hasar.KAPORTA.search(_kucuk(ad)):
        return None
    kokler = [w[:4] for w in re.findall(r"\w+", aciklama._ascii(ad)) if len(w) >= 4 and w not in ("orta", "yarim")]
    if not kokler:
        return None
    anahtar = hasar.parca_anahtari(ad)
    if anahtar and any(hasar.parca_anahtari(p) == anahtar and d != durum for p, d, _, _ in parca_bul(metin)):
        return None
    for b_bas, b_son in _bolumler(t):
        bolum_a = ta[b_bas:b_son]
        konum = next((bolum_a.find(k) for k in kokler if k in bolum_a), -1)
        if konum >= 0 and re.search(_DURUM_KOKU[durum], t[b_bas:b_son]):
            return alinti(metin, b_bas + konum, b_bas + konum + 4)
    return None


# --- kullanım geçmişi ---
_BAYI = re.compile(r"kredi|taksit|vade|araçlarımız|finans|peşinat|%\s*\d|\d\s*ay\b")
_KULLANIM = [
    ("taksi", re.compile(r"\btaksi(?:den|ydi|ymiş|yken|lik|li)?\b")),
    ("ticari", re.compile(r"\bticari(?:den)?\s+(?:plaka\w*|kay[ıi]t\w*|olarak|çıkma\w*|ruhsat\w*|kullan\w*|araç olarak)|"
                          r"\bticariden\b|şirket arac[ıi]\w*")),
    ("kiralik", re.compile(r"\bkiral[ıi]k(?:tan)?\s+(?:çıkma\w*|şirket\w*|firma\w*)|rent\s*a\s*car|\bfilo(?:dan)?\s+"
                           r"(?:çıkma\w*|arac\w*)|kiralama şirket\w*|leasing\w*\s+çıkma")),
]
_KULLANIM_OLUMSUZ = re.compile(r"^[^,]{0,30}?\b(?:değil\w*|yok\w*|olmam\w*|olmad\w*)")
_KULLANIM_IZI = re.compile(r"taksi|ticari|kiral[ıi]k|\bfilo|rent\s*a\s*car|şirket arac")
KULLANIM_CEVAPLARI = ["taksi", "ticari", "kiralik", "hususi", "ilgisiz", "belirsiz"]
# Modelin cevabı ancak cümlede ilgili sözcük geçiyorsa alınır ("ticari amaçla" cümlesine "taksi" denmez)
_CEVAP_IZI = {"taksi": re.compile(r"taksi"), "ticari": re.compile(r"ticari|şirket"),
              "kiralik": re.compile(r"kiral[ıi]k|kiralama|\bfilo|rent\s*a\s*car|leasing")}


def _kullanim(metin: str, t: str, c_bas: int, c_son: int, model_sor, sorulan: list) -> list[dict]:
    cumle = t[c_bas:c_son]
    if _BAYI.search(cumle) or not _KULLANIM_IZI.search(cumle):
        return []
    sonuc = []
    for deger, desen in _KULLANIM:
        for m in desen.finditer(t, c_bas, c_son):
            olumsuz = _KULLANIM_OLUMSUZ.match(t[m.end():c_son])
            sonuc.append(_bulgu("kullanim", "hususi" if olumsuz else deger, metin, m.start(), m.end(),
                                "iyi" if olumsuz else "dikkat"))
    if sonuc or model_sor is None or len(sorulan) >= EN_COK_MODEL_SORUSU:
        return sonuc
    sorulan.append(c_bas)
    try:
        cevap = model_sor(re.sub(r"\s+", " ", metin[c_bas:c_son]).strip())
    except Exception:  # Ollama kapalı ya da yanıt bozuk: bu cümle için bulgu yok
        return []
    if cevap in _CEVAP_IZI and (m := _CEVAP_IZI[cevap].search(t, c_bas, c_son)):
        return [_bulgu("kullanim", cevap, metin, m.start(), m.end(), "dikkat", "model", "orta")]
    return []


# --- mekanik, airbag, km, ekspertiz, hasar kaydı ---
_YAKIN = r"(?:[^\S\n]+[\wçğıöşü']+){0,3}?[^\S\n]+"  # aynı bölümde, en çok 3 sözcük arayla
_AIRBAG = r"(?:airbag|hava\s*yast[ıi])\w*"
_MOTOR = r"\bmotor\w*"
_SANZ = r"(?:\bşanz[ıi]man\w*|vites kutusu)"
_ISLEM = r"(?:revizyon\w*|rektifiye\w*|yapıld[ıi]|yapılm[ıi]ş|yenilen\w*|indi\b|indiril\w*|değiş\w*|tamir\w*|" \
         r"yağ yak\w*|yağ eksilt\w*|kapak conta\w*|silindir kapa\w*|arıza\w*|sorunlu)"
_SORUNSUZ = r"(?:sorunsuz\w*|hatasız\w*|kusursuz\w*|orijinal\w*|orjinal\w*|yapılmamış|açılmamış|inmemiş|masrafsız\w*|" \
            r"temiz\w*|sıfır ayarında)"
_BAKIM = re.compile(r"yağ\w*\s+(?:ve\s+\w+\s+)?(?:değiş|filtre)|yağı\b|filtre|bakım|takoz|kulak|buji|kayış|triger|"
                    r"kayışı|conta(?!\w*\s*yak)")
_DIGER = [
    ("airbag", "acmis", "dikkat", re.compile(_AIRBAG + _YAKIN + r"(?:açt[ıi]|açm[ıi]ş|açıld[ıi]|açılm[ıi]ş|patla\w*|"
                                             r"değiş\w*|yenilen\w*)")),
    ("airbag", "orijinal", "iyi", re.compile(_AIRBAG + _YAKIN + r"(?:orijinal\w*|orjinal\w*|açmamış|açmadı|"
                                             r"sorunsuz\w*|hatasız|yerinde)")),
    ("motor", "islem", "dikkat", re.compile(_MOTOR + _YAKIN + _ISLEM + r"|\brektifiye\w*")),
    ("motor", "sorunsuz", "iyi", re.compile(_MOTOR + _YAKIN + _SORUNSUZ)),
    ("sanzuman", "islem", "dikkat", re.compile(_SANZ + r"(?:[^\S\n]+[\wçğıöşü']+){0,3}?[^\S\n]*" + _ISLEM)),
    ("sanzuman", "sorunsuz", "iyi", re.compile(_SANZ + _YAKIN + _SORUNSUZ)),
    ("km", "supheli", "dikkat", re.compile(r"(?:\bkm|kilometre)\w*(?:\W+[\wçğıöşü]+){0,2}?\W+(?:oynanm\w*|düşürül\w*|"
                                           r"düşük gösteri\w*|şüpheli|sorunlu)")),
    ("km", "orijinal", "iyi", re.compile(r"(?:orijinal|orjinal|gerçek)\s+(?:[\d.]+\s*)?(?:bin\s*)?(?:km|kilometre)\b|"
                                         r"(?:\bkm|kilometre)\w*(?:\W+[\wçğıöşü]+){0,2}?\W+(?:orijinal\w*|orjinal\w*|"
                                         r"garantili)")),
    ("ekspertiz", "fotograflarda", "bilgi", re.compile(r"(?:eksper|exper)\w*(?:\W+[\wçğıöşü]+){0,4}?\W+"
                                                       r"(?:fotoğraf\w*|foto\w*|resim\w*|şema\w*|ekte\b|aşağıda)")),
    ("agir_hasar", False, "iyi", re.compile(r"ağır hasars[ıi]z|ağır hasar (?:kayd[ıi]\w* )?(?:yok\w*|bulunm\w*)|"
                                            r"ağır hasar kay[ıi]tl[ıi] değil")),
    ("agir_hasar", True, "dikkat", re.compile(r"ağır hasar kay[ıi]tl[ıi](?! değil)\w*|ağır hasarl[ıi]\w*")),
    ("hasar_kaydi", False, "iyi", re.compile(r"tramersiz|(?<!ağır )(?:tramer|hasar) kayd[ıi]\w*\s*(?:yok\w*|bulunm\w*)|"
                                             r"(?<!ağır )hasar kay[ıi]ts[ıi]z|tramer yok")),
]


_SAYILI = re.compile(r"\b(\d{1,2}|bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on)\s*(?:adet\s*)?parça\w*\s*"
                     r"(lokal boya\w*|boya\w*|değiş\w*)|\b(lokal boya\w*|boya\w*|değişen)\s*:?\s*"
                     r"(\d{1,2}|bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on)\s*(?:adet\s*)?parça")
_SAYI_ADI = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}


def _anahtar(b: dict):
    d = b["deger"]
    if b["tur"] == "parca":
        return ("parca", hasar.parca_anahtari(d["parca"]) or d["parca"], d["durum"])
    if b["tur"] == "parca_sayisi":
        return ("parca_sayisi", d["durum"])
    if b["tur"] in ("airbag", "motor", "sanzuman", "km", "agir_hasar", "kullanim"):
        return (b["tur"], d)
    return (b["tur"],)


def cikar(metin: str, alanlar: dict | None = None,
          model_sor: Callable[[str], str] | None = None) -> list[dict]:
    """Açıklamadaki bulgular, metindeki sırayla. `alanlar`: birleştirilmiş açıklama analizi (modelin parçaları buradan
    alınıp alıntıyla doğrulanır). `model_sor`: kuralın karar veremediği kullanım cümlesini sınıflandıran dar soru."""
    t = _kucuk(metin)
    if len(t) != len(metin):  # büyük/küçük harf dönüşümü uzunluğu değiştirdiyse konumlar kayar
        metin = t
    bulunan: list[tuple[int, dict]] = []

    e = aciklama.tramer_eslesme(t)
    if e:
        bulunan.append((e[1], _bulgu("tramer", e[0], metin, e[1], e[2], "dikkat" if e[0] else "iyi")))
    for ad, durum, bas, son in parca_bul(metin):
        bulunan.append((bas, {**_bulgu("parca", {"parca": ad, "durum": durum}, metin, bas, son, "dikkat")}))
    for m in _SAYILI.finditer(t):
        sayi, soz = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        adet = int(sayi) if sayi.isdigit() else _SAYI_ADI[sayi]
        if 0 < adet <= 13:
            bulunan.append((m.start(), _bulgu("parca_sayisi", {"durum": _durum_adi(soz), "adet": adet},
                                              metin, m.start(), m.end(), "dikkat")))
    kural = aciklama.kural_cikar(metin)
    beyanlar = []
    if kural["boyali_parcalar"] == [] and kural["degisen_parcalar"] == []:
        beyanlar.append(("hatasiz", r"\bhatas[ıi]z"))
    if not beyanlar and kural["boyali_parcalar"] == []:
        beyanlar.append(("boyasiz", r"\bboyas[ıi]z"))
    if not beyanlar and kural["degisen_parcalar"] == []:
        beyanlar.append(("degisensiz", r"\bdeğişens[ıi]z|değişen(?:i| parça)? (?:yok|bulunmamaktadır)"))
    for deger, desen in beyanlar:
        if m := aciklama.genel_beyan_eslesme(t, desen):
            bulunan.append((m.start(), _bulgu("genel_beyan", deger, metin, m.start(), m.end(), "iyi")))

    sorulan: list[int] = []
    for c_bas, c_son in _cumleler(t):
        for b in _kullanim(metin, t, c_bas, c_son, model_sor, sorulan):
            bulunan.append((c_bas, b))
        if _BAYI.search(t[c_bas:c_son]) and not re.search(r"tramer|hasar|boya|değiş", t[c_bas:c_son]):
            continue
        for tur, deger, ton, desen in _DIGER:
            for m in desen.finditer(t, c_bas, c_son):
                if tur in ("motor", "sanzuman") and deger == "islem" and _BAKIM.search(m.group(0)):
                    continue
                if tur == "hasar_kaydi" and e and e[0]:
                    continue
                bulunan.append((m.start(), _bulgu(tur, deger, metin, m.start(), m.end(), ton)))
                break

    for alan, durum in (("degisen_parcalar", "degisen"), ("boyali_parcalar", "boyali"),
                        ("lokal_boyali_parcalar", "lokal_boyali")):
        for ad in (alanlar or {}).get(alan) or []:
            if (a := parca_alintisi(metin, ad, durum)) is not None:
                bulunan.append((metin.find(a) if a in metin else len(metin),
                                {"tur": "parca", "deger": {"parca": ad, "durum": durum}, "alinti": a,
                                 "yontem": "model", "guven": "orta", "ton": "dikkat"}))

    # Aynı bulgu bir kez; kuralın bulduğu, modelinkinden önce gelir. Sonuç metindeki sırayla.
    secilen, gorulen = [], set()
    for poz, b in sorted(bulunan, key=lambda x: (x[1]["yontem"] != "kural", x[0])):
        if (k := _anahtar(b)) not in gorulen:
            gorulen.add(k)
            secilen.append((poz, b))
    return [b for _, b in sorted(secilen, key=lambda x: x[0])]


KULLANIM_SEMA = {"type": "object", "properties": {"cevap": {"type": "string", "enum": KULLANIM_CEVAPLARI}},
                 "required": ["cevap"]}
KULLANIM_SISTEM = (
    "İkinci el araç ilanından bir cümle verilecek. Cümle, satılan aracın geçmişte taksi, ticari (şirket/ticari plaka) "
    "ya da kiralık (rent a car, filo) olarak kullanıldığını mı söylüyor? taksi/ticari/kiralik: bu aracın böyle "
    "kullanıldığı açıkça söyleniyor. hususi: böyle kullanılmadığı söyleniyor. ilgisiz: bayi reklamı, kredi koşulu, "
    "başka araçlar ya da kullanım geçmişiyle ilgisiz. belirsiz: karar verilemiyor.")


def ollama_sor(cumle: str) -> str:
    """Kullanım sorusunu yerel modele sorar; cevap KULLANIM_CEVAPLARI'ndan biri."""
    from app.config import ayarlar
    with aciklama.ollama_istemcisi() as c:
        r = c.post(f"{ayarlar.ollama_url.rstrip('/')}/api/chat", json={
            "model": ayarlar.ollama_model, "stream": False, "format": KULLANIM_SEMA, "options": {"temperature": 0},
            "messages": [{"role": "system", "content": KULLANIM_SISTEM}, {"role": "user", "content": cumle}]})
        r.raise_for_status()
        cevap = json.loads(r.json()["message"]["content"])
    return cevap.get("cevap") if isinstance(cevap, dict) else "belirsiz"
