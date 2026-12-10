import pytest
from fastapi.testclient import TestClient

from app import aciklama, ai, serbest
from app.config import ayarlar
from app.db import get_session
from app.main import app
from tests.test_aciklama import ollama_sahte
from tests.yardimci import ilan_ekle

MARKALAR = {"volkswagen": "Volkswagen", "renault": "Renault", "fiat": "Fiat"}
MODELLER = {"volkswagen": {"passat": "Passat", "golf": "Golf"}, "renault": {"clio": "Clio"}, "fiat": {"egea": "Egea"}}


def kural(metin):
    return serbest.kural_cevir(metin, MARKALAR, MODELLER)


def test_ornek_cumle():
    f, cevrilemeyen = kural("2018 sonrası, boyasız, dizel Passat, 1,5 milyon altı")
    assert f["yil_min"] == 2018 and f["yil_max"] is None
    assert f["yakitlar"] == ["dizel"]
    assert f["modeller"] == ["volkswagen/passat"] and f["markalar"] == []
    assert f["fiyat_max"] == 1500000
    assert cevrilemeyen == []  # boyasız hasar tercihine önerilir


@pytest.mark.parametrize("metin,beklenen", [
    ("2015-2019 arası", {"yil_min": 2015, "yil_max": 2019}),
    ("2012 öncesi olmasın, 2012 ve üzeri", {"yil_min": 2012}),
    ("2016 model", {"yil_min": 2016, "yil_max": 2016}),
    ("150 bin km altı", {"km_max": 150000}),
    ("km 120.000'den az", {"km_max": 120000}),
    ("50 bin km üstü", {"km_min": 50000}),
    ("800 bin tl altı", {"fiyat_max": 800000}),
    ("500-700 bin arası", {"fiyat_min": 500000, "fiyat_max": 700000}),
    ("bütçem 1.250.000 TL", {"fiyat_max": 1250000}),
    ("2 milyon üstü", {"fiyat_min": 2000000}),
])
def test_sayilar(metin, beklenen):
    f, _ = kural(metin)
    for k, v in beklenen.items():
        assert f[k] == v, k


def test_secenekler():
    f, _ = kural("otomatik, benzinli, beyaz veya gümüş gri sedan, galeriden, İzmir ya da Ankara")
    assert f["vitesler"] == ["otomatik"] and f["yakitlar"] == ["benzin"]
    assert f["renkler"] == ["Beyaz", "Gümüş Gri"] and f["kasalar"] == ["Sedan"]
    assert f["satici_tipleri"] == ["galeri"] and set(f["iller"]) == {"İzmir", "Ankara"}


def test_lpg_ve_yari_otomatik():
    f, _ = kural("LPG'li yarı otomatik Clio")
    assert f["yakitlar"] == ["benzin_lpg"] and f["vitesler"] == ["yari_otomatik"]
    assert f["modeller"] == ["renault/clio"]


def test_sadece_marka():
    f, _ = kural("Fiat, manuel, hatchback")
    assert f["markalar"] == ["fiat"] and f["modeller"] == []
    assert f["vitesler"] == ["duz"] and f["kasalar"] == ["Hatchback/3", "Hatchback/5"]


def test_km_fiyata_karismaz():
    f, _ = kural("100 bin km altı, 600 bin altı")
    assert f["km_max"] == 100000 and f["fiyat_max"] == 600000


@pytest.fixture
def anahtarsiz(monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", None)


def test_model_eksikleri_doldurur_ve_dogrulanir(monkeypatch, anahtarsiz):
    yanit = {"markalar": ["toyota", "uydurma"], "modeller": ["toyota/corolla", "toyota/yaris"],
             "yakitlar": ["hibrit", "nukleer"], "iller": ["Bursa", "Atlantis"], "yil_min": 2018, "fiyat_max": 3}
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte(yanit))
    sonuc = serbest.cevir("hibrit Corolla Bursa civarı 2017 sonrası", {"toyota": "Toyota", **MARKALAR}, MODELLER)
    f = sonuc["filtreler"]
    assert f["yil_min"] == 2017  # kural kazanır
    assert f["modeller"] == ["toyota/corolla"]  # yaris metinde yok, atıldı
    assert f["markalar"] == []  # model varken marka gerekmez; uydurma marka atıldı
    assert f["yakitlar"] == ["hibrit"] and f["iller"] == ["Bursa"]
    assert f["fiyat_max"] is None  # metinde fiyat yok, modelin sayısı alınmaz
    assert sonuc["kaynak"] == f"kural + ollama:{ayarlar.ollama_model}"


def test_model_kapaliysa_yalnizca_kural(monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    s = serbest.cevir("dizel Golf", MARKALAR, MODELLER)
    assert s["filtreler"]["modeller"] == ["volkswagen/golf"] and s["kaynak"] == "kural"


def test_bulut_varsa_bulut(monkeypatch):
    monkeypatch.setattr(ayarlar, "anthropic_api_key", "k")
    monkeypatch.setattr(ai, "json_iste", lambda s, k, sema: {"renkler": ["Kırmızı"]})
    s = serbest.cevir("kırmızımsı bir şey", MARKALAR, MODELLER)
    assert s["filtreler"]["renkler"] == ["Kırmızı"] and s["kaynak"] == f"kural + bulut:{ayarlar.anthropic_model}"


def test_api(session, monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    ilan_ekle(session, 1, fiyat=1, marka="Volkswagen", model="Passat")
    app.dependency_overrides[get_session] = lambda: session
    try:
        r = TestClient(app).post("/api/aramalar/serbest", json={"metin": "2018 sonrası dizel Passat, hasarsız"})
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 200
    d = r.json()
    assert d["filtreler"]["modeller"] == ["volkswagen/passat"] and d["cevrilemeyen"] == []
    assert d["hasar_onerisi"] == {"en_cok_degisen": 0, "en_cok_boyali": 0}
    assert d["hasar_aciklamalari"] == ["Değişen parça olmasın", "Boyalı parça olmasın"]


def test_marka_listesi_bosken_yaygin_markalar_ve_oneksiz_model(monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi",
                        lambda: ollama_sahte({"markalar": ["volkswagen"], "modeller": ["passat"]}))
    s = serbest.cevir("dizel Passat", {}, {})
    assert s["filtreler"]["modeller"] == ["volkswagen/passat"] and s["filtreler"]["markalar"] == []


def test_taninmayan_model_sessizce_dusmez(monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi",
                        lambda: ollama_sahte({"markalar": ["zzmarka"], "modeller": ["zzmarka/qwerty"]}))
    s = serbest.cevir("dizel Qwerty", {}, {})
    assert s["filtreler"]["modeller"] == [] and "qwerty (marka/model tanınmadı)" in s["cevrilemeyen"]


def hasar(metin):
    return serbest.hasar_ayikla(serbest._kucuk(metin))[0]


@pytest.mark.parametrize("metin,beklenen", [
    ("değişensiz Passat", {"en_cok_degisen": 0}),
    ("değişen olmasın", {"en_cok_degisen": 0}),
    ("boyasız", {"en_cok_boyali": 0}),
    ("boya olmasın", {"en_cok_boyali": 0}),
    ("hatasız boyasız", {"en_cok_degisen": 0, "en_cok_boyali": 0}),
    ("orijinal olsun", {"en_cok_degisen": 0, "en_cok_boyali": 0}),
    ("en fazla 2 değişen", {"en_cok_degisen": 2}),
    ("en çok 3 parça boyalı", {"en_cok_boyali": 3}),
    ("1 değişene kadar olabilir", {"en_cok_degisen": 1}),
    ("tramersiz", {"tramer_ust": 0}),
    ("hasar kaydı olmasın", {"tramer_ust": 0}),
    ("tramer 20 bin altı", {"tramer_ust": 20000}),
    ("tramer en fazla 15.000 TL", {"tramer_ust": 15000}),
    ("30 bine kadar tramer", {"tramer_ust": 30000}),
    ("ağır hasar kayıtlı olmasın", {"agir_hasar": True}),
    ("ağır hasarsız", {"agir_hasar": True}),
    ("kaput değişen olmasın", {"parcalar": {"kaput": "degisen"}}),
    ("tavanı boyasız", {"parcalar": {"tavan": "boya"}}),
    ("sağ ön kapısı orijinal", {"parcalar": {"sag_on_kapi": "boya"}}),
    ("kapılar boyasız", {"parcalar": {k: "boya" for k in ("sol_on_kapi", "sol_arka_kapi", "sag_on_kapi", "sag_arka_kapi")}}),
    ("dizel Passat", {}),
])
def test_hasar_istekleri(metin, beklenen):
    assert hasar(metin) == beklenen


def test_tramer_tutari_fiyata_karismaz():
    f, cevrilemeyen = kural("tramer 20 bin altı, 800 bin altı, ekspertizli")
    assert f["fiyat_max"] == 800000 and cevrilemeyen == ["ekspertizli"]


def test_yonu_belirsiz_parca_cevrilemeyene_duser():
    oneri, aciklamalar, cevrilemeyen = serbest.hasar_ayikla("kapı boyasız")[:3]
    assert oneri == {} and cevrilemeyen == ["kapı boyasız (hangi parça olduğu anlaşılmadı)"]


def test_hasar_aciklamalari():
    assert serbest.hasar_aciklamalari({"parcalar": {"kaput": "degisen", "tavan": "boya"}, "en_cok_degisen": 1,
                                       "tramer_ust": 20000, "agir_hasar": True}) == [
        "Kaput: değişen olmasın", "Tavan: boya da olmasın", "En fazla 1 değişen parça",
        "Tramer en fazla 20.000 TL", "Ağır hasar kayıtlı olmasın"]


def test_cevir_hasar_onerisi_yoksa_none(monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    s = serbest.cevir("dizel Golf", MARKALAR, MODELLER)
    assert s["hasar_onerisi"] is None and s["hasar_aciklamalari"] == []


def test_model_tramer_tutarini_fiyat_sanamaz(monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({"fiyat_max": 20000}))
    s = serbest.cevir("dizel Golf, tramer 20 bin altı", MARKALAR, MODELLER)
    assert s["filtreler"]["fiyat_max"] is None and s["hasar_onerisi"] == {"tramer_ust": 20000}


def test_model_kuralin_kullandigi_sayiyi_baska_alana_yazamaz(monkeypatch, anahtarsiz):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({"yil_min": 2015, "yil_max": 2015}))
    f = serbest.cevir("2015 sonrası dizel Golf", MARKALAR, MODELLER)["filtreler"]
    assert f["yil_min"] == 2015 and f["yil_max"] is None
