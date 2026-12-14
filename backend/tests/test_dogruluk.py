from datetime import datetime, timezone

from app import dogruluk, hasar
from app.hasar import PARCALAR
from app.models import IlanFotografi
from tests.yardimci import ilan_ekle

TAM = {p: "orijinal" for p in PARCALAR}


def _ilan(session, no, site, **diger):
    i = ilan_ekle(session, no, fiyat=1, **diger)
    hasar.site_kaydet(session, i, site, datetime.now(timezone.utc))
    return i


def test_sec_belgelileri_once_alir_ve_eksigi_soyler(session):
    a = _ilan(session, 1, {"parcalar": TAM})
    b = _ilan(session, 2, {"parcalar": {**TAM, "kaput": "degisen"}})
    session.add(IlanFotografi(ilan_id=b.id, url="u", sira=0, durum="tamam", sinif="tramer_ekrani",
                              okuma={"okunabilir": True, "toplam": 0}, ilk_gorulme=datetime.now(timezone.utc)))
    session.flush()
    v = dogruluk.sec(session, adet=2, belgeli_en_az=15)
    assert [e["ilan_id"] for e in v["etiketler"]] == [b.id, a.id]
    assert v["belgeli"] == 1 and v["eksik_belgeli"] == 14
    e = v["etiketler"][0]
    assert e["parcalar"]["kaput"] == "degisen" and e["onaylandi"] is False and e["celiski"] is False


def test_olc(session):
    a = _ilan(session, 1, {"parcalar": {**TAM, "kaput": "degisen"}, "tramer": 5000})
    b = _ilan(session, 2, {"parcalar": TAM, "tramer": 0})
    ea, eb = dogruluk.on_etiket(a), dogruluk.on_etiket(b)
    ea.update(onaylandi=True)  # doğru
    eb.update(onaylandi=True, tramer=12000, kullanim="taksi",
              parcalar={**eb["parcalar"], "tavan": "degisen", "bagaj": None})  # tavanı ve tramerı kaçırdı
    onaysiz = {**dogruluk.on_etiket(b), "onaylandi": False}
    m = dogruluk.olc(session, [ea, eb, onaysiz])
    assert m["onayli"] == 2 and m["toplam"] == 3
    assert m["parca_sayisi"] == 25 and m["parca_dogrulugu"] == round(24 / 25, 3)
    assert m["degisen_duyarliligi"] == 0.5 and m["tramer_duyarliligi"] == 0.5
    assert m["kullanim"] == {"dogru_pozitif": 0, "yanlis_pozitif": 0, "kacan": 1, "duyarlilik": 0.0, "kesinlik": None}
    assert {"ilan_id": b.id, "konu": "tavan", "gercek": "degisen", "tahmin": "orijinal"} in m["hatalar"]
