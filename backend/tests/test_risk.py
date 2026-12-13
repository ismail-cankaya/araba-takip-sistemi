from datetime import datetime, timezone

from app import risk
from app.hasar import PARCALAR
from app.models import IlanDetayi, IlanFotografi
from tests.yardimci import ilan_ekle

TAM_SITE = {p: "orijinal" for p in PARCALAR}


def _h(site=None, alanlar=None, bulgular=None, eks=(), tra=()):
    return risk.hesapla(site, alanlar, bulgular, list(eks), list(tra))


def test_kaynak_yoksa_profil_yok():
    assert _h() is None


def test_ekspertiz_siteyi_ezer_ve_celiski_yazilir():
    """Çıkış noktası: site "orijinal" diyor, fotoğraftaki ekspertizde boyalı ve değişen var."""
    p = _h(site={"parcalar": TAM_SITE, "tramer": 0},
           eks=[{"parcalar": {"kaput": "degisen", "tavan": "boyali", "bagaj": "orijinal"}, "okunabilir": True}])
    assert p["sinif"] == "degisenli"
    k = p["parcalar"]["kaput"]
    assert (k["durum"], k["dayanak"], k["guven"]) == ("degisen", "ekspertiz", "yuksek")
    assert k["kaynaklar"] == {"ekspertiz": "degisen", "site": "orijinal"}
    assert p["parcalar"]["bagaj"]["celiski"] is None
    assert "Kaput: ekspertiz görseli: değişen, site: orijinal" in p["celiskiler"]
    assert "Tavan: ekspertiz görseli: boyalı, site: orijinal" in p["celiskiler"]
    assert p["kaynaklar"] == ["ekspertiz", "site"]


def test_okunamayan_ekspertiz_sayilmaz():
    p = _h(site={"parcalar": TAM_SITE}, eks=[{"parcalar": {"kaput": "degisen"}, "okunabilir": False}])
    assert p["sinif"] == "hasarsiz" and p["parcalar"]["kaput"]["kaynaklar"] == {"site": "orijinal"}


def test_eksik_bilgi_belirsiz_kalir():
    p = _h(site={"parcalar": {"kaput": "orijinal"}})
    assert p["sinif"] == "bilinmiyor" and p["bilinen_parca"] == 1
    assert p["parcalar"]["tavan"] == {"durum": None, "kaynaklar": {}, "dayanak": None, "guven": "belirsiz", "celiski": None}
    assert set(p["belirsiz"]) == {"parcalar", "tramer", "agir_hasar", "kullanim"}


def test_aciklamanin_genel_beyani_orta_guven():
    p = _h(alanlar={"surum": 3, "boyali_parcalar": [], "degisen_parcalar": [], "tramer_tutari": None})
    assert p["sinif"] == "hasarsiz"
    assert {v["guven"] for v in p["parcalar"].values()} == {"orta"}


def test_parcasi_belirsiz_hasar_hasarsiz_saydirmaz():
    p = _h(site={"parcalar": TAM_SITE}, alanlar={"surum": 3, "boyali_parcalar": ["birkaç parça önemsiz boya"],
                                                "degisen_parcalar": []})
    assert p["sinif"] == "boyali"
    assert p["belirsiz_hasar"] == [{"ad": "birkaç parça önemsiz boya", "durum": "boyali", "kaynak": "aciklama"}]
    p = _h(site={"parcalar": TAM_SITE}, alanlar={"surum": 3, "lokal_boyali_parcalar": ["sağ çamurluk"]})
    assert p["sinif"] == "boyali" and p["belirsiz_hasar"][0]["durum"] == "lokal"


def test_tramer_gorseli_ve_pay():
    p = _h(site={"parcalar": {}, "tramer": 1204}, tra=[{"toplam": 1203.89, "okunabilir": True, "hasar_kaydi_yok": False}])
    assert p["tramer"]["dayanak"] == "tramer_gorseli" and p["tramer"]["celiski"] is None
    p = _h(site={"parcalar": {}, "tramer": 0}, tra=[{"toplam": 25000, "okunabilir": True}])
    assert p["tramer"]["tutar"] == 25000 and "Tramer: tramer görseli: 25.000 TL, site: 0 TL" in p["celiskiler"]
    p = _h(tra=[{"kayitlar": [], "toplam": None, "hasar_kaydi_yok": True, "okunabilir": True}])
    assert p["tramer"]["tutar"] == 0


def test_kullanim_en_kotusu_ve_notlar():
    b = [{"tur": "kullanim", "deger": "ticari", "alinti": "ticari kullanıldı", "guven": "yuksek"},
         {"tur": "kullanim", "deger": "taksi", "alinti": "taksiden çıkma", "guven": "orta"},
         {"tur": "airbag", "deger": "acmis", "alinti": "airbag açmış", "ton": "kotu"},
         {"tur": "agir_hasar", "deger": True, "alinti": "ağır hasar kayıtlı"}]
    p = _h(site={"parcalar": TAM_SITE, "agir_hasar": False}, bulgular=b)
    assert p["kullanim"] == {"deger": "taksi", "alinti": "taksiden çıkma", "kaynak": "aciklama", "guven": "orta"}
    assert [n["tur"] for n in p["notlar"]] == ["airbag"]
    assert p["sinif"] == "agir" and p["agir_hasar"]["deger"] is True
    assert "Ağır hasar: site: yok, açıklama: var" in p["celiskiler"]


def test_guncelle_hasar_ve_foto_ile(session):
    simdi = datetime.now(timezone.utc)
    i = ilan_ekle(session, 1, fiyat=1)
    from app import hasar
    hasar.site_kaydet(session, i, {"parcalar": TAM_SITE, "tramer": 0}, simdi)
    assert i.risk["sinif"] == "hasarsiz"
    session.add(IlanFotografi(ilan_id=i.id, url="u", sira=0, aktif=False, durum="tamam", sinif="ekspertiz_raporu",
                              okuma={"parcalar": {"kaput": "boyali"}, "okunabilir": True}, ilk_gorulme=simdi))
    session.add(IlanDetayi(ilan_id=i.id, metin_ozeti="x", alanlar={}, kaynak="kural", durum="tamam", zaman=simdi,
                           bulgular=[{"tur": "kullanim", "deger": "kiralik", "alinti": "kiralıktan"}]))
    session.flush()
    risk.guncelle(session, i)
    assert i.risk["sinif"] == "boyali" and i.risk["kullanim"]["deger"] == "kiralik"
