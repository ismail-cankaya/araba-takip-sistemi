from pathlib import Path

import pytest

from app import hasar

KLASOR = Path(__file__).parent / "ornekler_tarama"


def ORNEK(ad: str) -> str:
    return (KLASOR / ad).read_text(encoding="utf-8")


@pytest.mark.parametrize("ad,beklenen", [
    ("Motor Kaputu", "kaput"), ("kaput", "kaput"), ("ön kaput", "kaput"),
    ("arka kaput", "bagaj"), ("bagaj kapağı", "bagaj"), ("Bagaj", "bagaj"),
    ("sağ ön çam", "sag_on_camurluk"), ("Sol Arka Çamurluk", "sol_arka_camurluk"),
    ("SAĞ ÖN KAPI", "sag_on_kapi"), ("ön tampon", "on_tampon"), ("tavan", "tavan"),
    ("sağ çamurluk", None), ("ön kapılar", None), ("lastikler", None), ("direkler", None),
])
def test_parca_anahtari(ad, beklenen):
    assert hasar.parca_anahtari(ad) == beklenen


def test_parcalar_sabit_sirada():
    assert hasar.PARCALAR == ["on_tampon", "kaput", "tavan", "bagaj", "arka_tampon", "sol_on_camurluk",
                              "sol_on_kapi", "sol_arka_kapi", "sol_arka_camurluk", "sag_on_camurluk",
                              "sag_on_kapi", "sag_arka_kapi", "sag_arka_camurluk"]
    assert set(hasar.PARCA_ADLARI) == set(hasar.PARCALAR)


def test_arabam_hasar():
    s = hasar.arabam_hasar(ORNEK("arabam_hasar.html"))
    assert s["parcalar"]["kaput"] == "degisen" and s["parcalar"]["sag_on_camurluk"] == "degisen"
    assert s["parcalar"]["bagaj"] == "boyali" and s["parcalar"]["sol_on_kapi"] == "boyali"
    assert "tavan" not in s["parcalar"]  # notset
    assert len(s["parcalar"]) == 7
    assert s["tramer"] is None and s["agir_hasar"] is None and s["diger"] == []


def test_arabam_tramer_tutari():
    html = ORNEK("arabam_hasar.html").replace("Tramer tutarı belirtilmemiş", "Tramer tutarı: 12.500 TL")
    assert hasar.arabam_hasar(html)["tramer"] == 12500


def test_arabam_lokal_boya():
    html = ORNEK("arabam_hasar.html").replace(
        '"Name":"Tavan","Value":"0","ImagePath":null,"Order":5,"ValueDescription":"Belirtilmemiş","ValueText":"notset"',
        '"Name":"Tavan","Value":"4","ImagePath":null,"Order":5,"ValueDescription":"Lokal Boyalı","ValueText":"localpainted"')
    assert hasar.arabam_hasar(html)["parcalar"]["tavan"] == "lokal"


def test_arabam_hasar_yok_ya_da_bozuk():
    assert hasar.arabam_hasar("<html></html>") is None
    assert hasar.arabam_hasar('<div id="tab-damage-information"><script>window.damage = [bozuk</script></div>') is None


def test_sahibinden_hasar():
    s = hasar.sahibinden_hasar(ORNEK("sahibinden_hasar.html"))
    assert s["parcalar"]["sag_on_kapi"] == "degisen" and s["parcalar"]["kaput"] == "boyali"
    assert s["parcalar"]["sol_arka_kapi"] == "lokal" and s["parcalar"]["tavan"] == "orijinal"
    assert len(s["parcalar"]) == 13 and s["diger"] == ["Tavan (Dolu Eziği)"] and s["agir_hasar"] is False
    assert s["tramer"] is None


def test_sahibinden_agir_hasar_evet():
    html = ORNEK("sahibinden_hasar.html").replace("<span>Hayır</span>", "<span>Evet</span>")
    assert hasar.sahibinden_hasar(html)["agir_hasar"] is True


def test_sahibinden_bolum_yok():
    assert hasar.sahibinden_hasar("<html><body>yok</body></html>") is None


def test_hasar_bul_site_secer():
    assert hasar.hasar_bul("arabam", ORNEK("sahibinden_hasar.html")) is None
    assert hasar.hasar_bul("sahibinden", ORNEK("sahibinden_hasar.html")) is not None
    assert hasar.hasar_bul("arabam", ORNEK("arabam_hasar.html")) is not None
    assert hasar.hasar_bul("baska", "<html></html>") is None


def _site(parcalar, **diger):
    return {"parcalar": parcalar, "diger": [], "tramer": None, "agir_hasar": None, **diger}


def test_aciklama_kazanir_ve_celiski_yazilir():
    a = {"degisen_parcalar": [], "boyali_parcalar": None, "lokal_boyali_parcalar": None, "tramer_tutari": 8000}
    h = hasar.birlestir(_site({"kaput": "degisen", "tavan": "boyali"}), a)
    assert "kaput" not in h["parcalar"] and h["parcalar"]["tavan"] == "boyali" and h["tramer"] == 8000
    assert h["cakismalar"] == ["Sitede değişen: Kaput; açıklamada geçmiyor"]
    assert h["kaynaklar"] == ["site", "aciklama"]


def test_aciklama_parcayi_ezer_eslenemeyen_digere():
    h = hasar.birlestir(_site({"kaput": "boyali"}), {"degisen_parcalar": ["motor kaputu", "direkler"]})
    assert h["parcalar"]["kaput"] == "degisen" and h["diger"] == ["direkler (değişen)"]
    assert h["cakismalar"] == ["Kaput: sitede boyalı, açıklamada değişen"]


def test_boyasiz_aciklama_siteyi_ezer():
    site = _site({"kaput": "boyali", "tavan": "lokal", "bagaj": "boyali"})
    h = hasar.birlestir(site, {"boyali_parcalar": [], "lokal_boyali_parcalar": [], "degisen_parcalar": None})
    assert h["parcalar"] == {} and len(h["cakismalar"]) == 3


def test_hatasiz_aciklama_tum_site_parcalarini_orijinal_yapar():
    site = _site({"kaput": "orijinal", "tavan": "boyali"})
    h = hasar.birlestir(site, {"boyali_parcalar": [], "lokal_boyali_parcalar": [], "degisen_parcalar": []})
    assert h["parcalar"] == {"kaput": "orijinal", "tavan": "orijinal"}


def test_yalniz_aciklama_ve_yalniz_site():
    h = hasar.birlestir(None, {"boyali_parcalar": ["sağ arka kapı"], "agir_hasar": False, "tramer_tutari": None})
    assert h["parcalar"] == {"sag_arka_kapi": "boyali"} and h["kaynaklar"] == ["aciklama"]
    assert h["agir_hasar"] is False and h["cakismalar"] == []
    h = hasar.birlestir(_site({"kaput": "degisen"}, tramer=5000, agir_hasar=False, diger=["Tavan (Dolu Eziği)"]), None)
    assert h == {"parcalar": {"kaput": "degisen"}, "diger": ["Tavan (Dolu Eziği)"], "tramer": 5000,
                 "agir_hasar": False, "cakismalar": [], "kaynaklar": ["site"], "boyasiz": False,
                 "degisensiz": False}


def test_aciklamada_tramer_yoksa_site_tramer():
    h = hasar.birlestir(_site({}, tramer=3000, agir_hasar=True), {"tramer_tutari": None, "agir_hasar": None})
    assert h["tramer"] == 3000 and h["agir_hasar"] is True


def test_ikisi_de_yoksa_none():
    assert hasar.birlestir(None, None) is None


def test_ihlaller():
    h = {"parcalar": {"kaput": "degisen", "tavan": "boyali", "bagaj": "lokal"}, "tramer": 30000, "agir_hasar": True}
    t = {**hasar.VARSAYILAN_TERCIH, "parcalar": {"kaput": "degisen", "tavan": "boya", "bagaj": "boya"},
         "en_cok_boyali": 0, "tramer_ust": 20000, "agir_hasar": True}
    assert hasar.ihlaller(h, t) == ["kaput", "tavan", "boyali_sayisi", "tramer", "agir_hasar"]
    assert hasar.ihlaller(None, t) == []
    assert hasar.ihlaller({"parcalar": {}, "tramer": None, "agir_hasar": None}, t) == []


def test_ihlal_degisen_sayisi_ve_degisen_kurali_boyayi_affeder():
    h = {"parcalar": {"kaput": "boyali", "tavan": "degisen", "bagaj": "degisen"}, "tramer": None, "agir_hasar": None}
    t = {**hasar.VARSAYILAN_TERCIH, "parcalar": {"kaput": "degisen"}, "en_cok_degisen": 1}
    assert hasar.ihlaller(h, t) == ["degisen_sayisi"]


def test_varsayilan_tercih():
    assert hasar.VARSAYILAN_TERCIH == {"parcalar": {}, "en_cok_degisen": None, "en_cok_boyali": None,
                                       "tramer_ust": None, "agir_hasar": False, "eylem": "isaretle"}


# --- veritabanı ---
from app import aciklama  # noqa: E402
from tests.yardimci import SIMDI, ilan_ekle  # noqa: E402


def test_site_kaydet_hasari_hesaplar(session):
    ilan = ilan_ekle(session, 1, fiyat=400000)
    hasar.site_kaydet(session, ilan, _site({"kaput": "degisen"}), SIMDI)
    assert ilan.site_hasar["parcalar"] == {"kaput": "degisen"} and ilan.site_hasar["zaman"].startswith("2026-12-09")
    assert ilan.hasar["parcalar"]["kaput"] == "degisen" and ilan.hasar["kaynaklar"] == ["site"]


def test_aciklama_analizi_hasari_gunceller(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_cikar", lambda metin: aciklama.kural_cikar(metin))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    hasar.site_kaydet(session, ilan, _site({"kaput": "degisen", "tavan": "boyali"}), SIMDI)
    aciklama.analiz_et(session, ilan, "Araç değişensiz, bakımları yapıldı, temiz kullanıldı.", SIMDI)
    ilan = session.get(type(ilan), ilan.id)
    assert "kaput" not in ilan.hasar["parcalar"] and ilan.hasar["parcalar"]["tavan"] == "boyali"
    assert ilan.hasar["kaynaklar"] == ["site", "aciklama"]


def test_tercih_varsayilan_ve_kayit(session):
    assert hasar.tercih_getir(session) == hasar.VARSAYILAN_TERCIH
    yeni = {**hasar.VARSAYILAN_TERCIH, "parcalar": {"kaput": "degisen"}, "eylem": "gizle"}
    assert hasar.tercih_kaydet(session, yeni) == yeni
    assert hasar.tercih_getir(session) == yeni


def test_boyasiz_degisensiz_bayraklari():
    h = hasar.birlestir(None, {"boyali_parcalar": [], "lokal_boyali_parcalar": [], "degisen_parcalar": []})
    assert h["parcalar"] == {} and h["boyasiz"] is True and h["degisensiz"] is True
    h = hasar.birlestir(None, {"takas": True})
    assert h["boyasiz"] is False and h["degisensiz"] is False
    tam = {p: "orijinal" for p in hasar.PARCALAR}
    h = hasar.birlestir(_site({**tam, "tavan": "boyali"}), None)
    assert h["boyasiz"] is False and h["degisensiz"] is True
    h = hasar.birlestir(_site({"kaput": "orijinal"}), None)  # site 13 parçanın hepsini bildirmiyor
    assert h["boyasiz"] is False and h["degisensiz"] is False
    h = hasar.birlestir(_site(tam), {"degisen_parcalar": ["kaput"]})
    assert h["degisensiz"] is False and h["boyasiz"] is True


def test_kaporta_disi_kalemler_digere_girmez():
    a = {"degisen_parcalar": ["motor yağı", "aküsü", "lastikler", "sileceler", "tramer", "triger", "direkler",
                              "trigeri seti, bujiler, komple termostat"],
         "lokal_boyali_parcalar": ["bel altı"], "boyali_parcalar": ["komple boya", "sol taraf", "podye", "diştan komple"]}
    h = hasar.birlestir(None, a)
    assert h["diger"] == ["direkler (değişen)", "komple boya (boyalı)", "sol taraf (boyalı)", "podye (boyalı)",
                          "diştan komple (boyalı)", "bel altı (lokal boyalı)"]


TAM = {p: "orijinal" for p in hasar.PARCALAR}


def test_bakim_kalemleri_site_hasarini_silmez():
    site = _site({**TAM, "kaput": "degisen", "tavan": "boyali"})
    h = hasar.birlestir(site, {"degisen_parcalar": ["akü", "lastikler"], "boyali_parcalar": ["triger seti"]})
    assert h["parcalar"]["kaput"] == "degisen" and h["parcalar"]["tavan"] == "boyali"
    assert h["cakismalar"] == [] and h["boyasiz"] is False and h["degisensiz"] is False
    t = {**hasar.VARSAYILAN_TERCIH, "parcalar": {"kaput": "degisen"}}
    assert hasar.ihlaller(h, t) == ["kaput"]


def test_yonsuz_parca_adi_site_parcasini_silmez_ve_temiz_demez():
    site = _site({**TAM, "sag_on_camurluk": "degisen"})
    h = hasar.birlestir(site, {"degisen_parcalar": ["sağ çamurluk"]})
    assert h["parcalar"]["sag_on_camurluk"] == "degisen" and h["cakismalar"] == []
    assert h["diger"] == ["sağ çamurluk (değişen)"] and h["degisensiz"] is False


def test_yalniz_aciklamada_yonsuz_parca_degisensiz_saymaz():
    h = hasar.birlestir(None, {"degisen_parcalar": ["sağ çamurluk"], "boyali_parcalar": [],
                               "lokal_boyali_parcalar": []})
    assert h["degisensiz"] is False and h["boyasiz"] is True


def test_kesin_olmayan_analiz_siteyi_ezmez():
    site = _site({**TAM, "kaput": "boyali", "sag_on_kapi": "degisen"})
    a = {"boyali_parcalar": [], "lokal_boyali_parcalar": [], "degisen_parcalar": [], "tramer_tutari": None,
         "hasar_kaydi": False}
    h = hasar.birlestir(site, a, esas=False)
    assert h["parcalar"]["kaput"] == "boyali" and h["parcalar"]["sag_on_kapi"] == "degisen"
    assert h["boyasiz"] is False and h["degisensiz"] is False and h["cakismalar"] == []
    # kesin olmayan analiz yine de sitenin bilmediğini tamamlar
    h = hasar.birlestir(_site({"kaput": "boyali"}), {"degisen_parcalar": ["tavan"]}, esas=False)
    assert h["parcalar"] == {"kaput": "boyali", "tavan": "degisen"}


def test_guncelle_hatali_analizde_siteyi_esas_alir(session, monkeypatch):
    def kapali(_):
        raise RuntimeError("ollama kapalı")
    monkeypatch.setattr(aciklama, "ollama_cikar", kapali)
    ilan = ilan_ekle(session, 1, fiyat=400000)
    hasar.site_kaydet(session, ilan, _site({**TAM, "kaput": "degisen"}), SIMDI)
    aciklama.analiz_et(session, ilan, "Araç hatasız, değişensiz, bakımları yapıldı, temiz kullanıldı.", SIMDI)
    ilan = session.get(type(ilan), ilan.id)
    assert ilan.hasar["parcalar"]["kaput"] == "degisen" and ilan.hasar["degisensiz"] is False


def test_yeniden_analiz_hasari_degistirir(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_cikar", lambda metin: aciklama.kural_cikar(metin))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    aciklama.analiz_et(session, ilan, "Araç değişensiz, bakımları yapıldı, temiz kullanıldı.", SIMDI)
    assert session.get(type(ilan), ilan.id).hasar["degisensiz"] is True
    aciklama.analiz_et(session, ilan, "Bagaj kapağı değişen, bakımları yapıldı, temiz kullanıldı.", SIMDI)
    assert session.get(type(ilan), ilan.id).hasar["degisensiz"] is False
