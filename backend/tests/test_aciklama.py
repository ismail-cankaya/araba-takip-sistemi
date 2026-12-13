import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import aciklama
from app.db import get_session
from app.main import app
from app.models import IlanDetayi
from tests.yardimci import SIMDI, ilan_ekle

METIN = ("Aracım 2014 model, 168.000 km. Sol ön çamurluk lokal boyalı, kaput değişen. "
         "12.500 TL tramer kaydı var. Takas olmaz. Bilgi için 0532 123 45 67 arayın, ali@ornek.com")


def ollama_sahte(icerik: dict | str, durum: int = 200, cagrilar: list | None = None):
    def isle(istek: httpx.Request):
        if cagrilar is not None:
            cagrilar.append(json.loads(istek.content))
        govde = icerik if isinstance(icerik, str) else json.dumps(icerik)
        return httpx.Response(durum, json={"message": {"role": "assistant", "content": govde}})
    return httpx.Client(transport=httpx.MockTransport(isle))


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_telefon_ve_eposta_silinir():
    t = aciklama.temizle(METIN)
    assert "0532" not in t and "45 67" not in t and "ali@" not in t
    assert "168.000 km" in t and "12.500 TL" in t
    assert aciklama.temizle("+90 (532) 123-45-67") == "[telefon]"


def test_kural_tramer_ve_parcalar():
    k = aciklama.kural_cikar(aciklama.temizle(METIN))
    assert k["tramer_tutari"] == 12500 and k["hasar_kaydi"] is True and k["takas"] is False
    k = aciklama.kural_cikar("Hatasız boyasız değişensiz, tramer kaydı yoktur. Acil satılık, pazarlık payı var.")
    assert k["hasar_kaydi"] is False and k["boyali_parcalar"] == [] and k["degisen_parcalar"] == []
    assert k["acil"] is True and k["pazarlik"] is True
    assert aciklama.kural_cikar("Tramer 8 bin TL")["tramer_tutari"] == 8000
    bos = aciklama.kural_cikar("Temiz araç.")
    assert bos["tramer_tutari"] is None and bos["boyali_parcalar"] is None


def test_url_den_ilan_no():
    assert aciklama.ilan_no("https://www.arabam.com/ilan/sahibinden-satilik-renault-clio/x/37192113") == "37192113"
    assert aciklama.ilan_no("https://www.arabam.com/ilan/x/37192113?tab=aciklama#a") == "37192113"
    assert aciklama.ilan_no("https://www.sahibinden.com/ilan/vasita-otomobil-renault-1234567890/detay") == "1234567890"
    assert aciklama.ilan_no("https://www.arabam.com/ikinci-el/otomobil") is None


def test_ollama_sonucu_kuralin_ustune_yazar(session, monkeypatch):
    cagrilar = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte(
        {"degisen_parcalar": ["kaput"], "lokal_boyali_parcalar": ["sol ön çamurluk"], "tramer_tutari": 12500,
         "hasar_kaydi": True, "sinyaller": ["Takas yok"]}, cagrilar=cagrilar))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    d = aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    assert d.durum == "tamam" and d.kaynak.startswith("ollama:")
    assert d.alanlar["degisen_parcalar"] == ["kaput"] and d.alanlar["takas"] is False  # kuraldan
    istek = cagrilar[0]
    assert istek["format"]["type"] == "object" and istek["options"]["temperature"] == 0
    assert "0532" not in json.dumps(istek, ensure_ascii=False)


def test_ollama_hatasinda_kural_kalir(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("bu json değil"))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    d = aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    assert d.durum == "hata" and d.kaynak == "kural" and d.alanlar["tramer_tutari"] == 12500
    assert "Ollama" in d.hata


def test_ayni_metin_tekrar_islenmez_ama_hata_yeniden_denenir(session, monkeypatch):
    cagrilar = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}, cagrilar=cagrilar))
    assert aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI).durum == "tamam"
    aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    assert len(cagrilar) == 1


def test_api_bilinmeyen_ilan_404(istemci):
    r = istemci.post("/api/aciklamalar", json={
        "kaynak": "arabam", "sayfa_url": "https://www.arabam.com/ilan/x/99999999", "metin": METIN})
    assert r.status_code == 404 and "arama sayfasını" in r.json()["detail"]


def test_api_ham_metin_saklanmaz(istemci, session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    ilan = ilan_ekle(session, 37192113, fiyat=400000)
    r = istemci.post("/api/aciklamalar", json={
        "kaynak": "arabam", "sayfa_url": "https://www.arabam.com/ilan/x/37192113", "metin": METIN})
    assert r.status_code == 200, r.text
    assert r.json()["alanlar"]["tramer_tutari"] == 12500
    d = session.scalar(select(IlanDetayi))
    kayit = json.dumps(d.alanlar, ensure_ascii=False) + d.metin_ozeti
    assert "çamurluk lokal boyalı" not in kayit and "0532" not in kayit
    assert istemci.get(f"/api/ilanlar/{ilan.id}").json()["aciklama"]["alanlar"]["takas"] is False


def test_tutarlilik_duzeltmeleri():
    metin = "Sol ön çamurluk lokal boyalı, kaput değişen. Tramer 22 bin. Ağır hasar kaydı yoktur."
    a = {"hasar_kaydi": False, "tramer_tutari": 22000, "boyali_parcalar": ["sol ön çamurluk", "tavan"],
         "lokal_boyali_parcalar": None, "degisen_parcalar": ["kaput"]}
    d = aciklama.tutarlilik(a, metin)
    assert d["hasar_kaydi"] is True
    assert d["boyali_parcalar"] == ["tavan"] and d["lokal_boyali_parcalar"] == ["sol ön çamurluk"]


def test_agir_hasar_yok_hasar_kaydi_yok_demek_degil():
    k = aciklama.kural_cikar("Ağır hasar kaydı yoktur, sağ kapı boyalı.")
    assert k["hasar_kaydi"] is None and k["agir_hasar"] is False


HASAR_HTML = (Path(__file__).parent / "ornekler_tarama" / "arabam_hasar.html").read_text(encoding="utf-8")


def test_api_yalniz_hasar_bolumu(istemci, session):
    ilan = ilan_ekle(session, 37192114, fiyat=400000)
    r = istemci.post("/api/aciklamalar", json={
        "kaynak": "arabam", "sayfa_url": "https://www.arabam.com/ilan/x/37192114", "hasar_html": HASAR_HTML})
    assert r.status_code == 200, r.text
    assert r.json()["durum"] == "hasar" and r.json()["kaynak"] == "site"
    session.refresh(ilan)
    assert ilan.hasar["parcalar"]["kaput"] == "degisen" and ilan.hasar["kaynaklar"] == ["site"]


def test_api_metin_ve_hasar_birlikte(istemci, session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    ilan = ilan_ekle(session, 37192115, fiyat=400000)
    r = istemci.post("/api/aciklamalar", json={
        "kaynak": "arabam", "sayfa_url": "https://www.arabam.com/ilan/x/37192115", "metin": METIN,
        "hasar_html": HASAR_HTML})
    assert r.status_code == 200, r.text
    session.refresh(ilan)
    assert ilan.hasar["kaynaklar"] == ["site", "aciklama"]


def test_api_ne_metin_ne_hasar_422(istemci, session):
    ilan_ekle(session, 37192116, fiyat=400000)
    r = istemci.post("/api/aciklamalar", json={
        "kaynak": "arabam", "sayfa_url": "https://www.arabam.com/ilan/x/37192116"})
    assert r.status_code == 422


@pytest.mark.parametrize("metin", ["Motor şanzıman hatasız, sağ ön kapı değişen", "mekanik olarak hatasız araç"])
def test_motor_hatasiz_boya_degisen_demek_degil(metin):
    a = aciklama.kural_cikar(metin)
    assert a["degisen_parcalar"] is None and a["boyali_parcalar"] is None


def test_hatasiz_tek_basina_temiz():
    a = aciklama.kural_cikar("Aracım hatasız, boyasız, tramer kaydı yoktur.")
    assert a["degisen_parcalar"] == [] and a["boyali_parcalar"] == []


# --- Aşama 0: canlı ilanlarda görülen hatalar ---
@pytest.mark.parametrize("metin, tutar", [
    ("HASAR KAYDI SADECE 1.522 TL EKSPERİ AŞAĞIDA İŞARETLİDİR", 1522),
    ("KİLOMETRESİ ORİJİNALDİR HASAR KAYDI YENİ KAYITLI 45000 BİN TL VARDIR ÇELİK SİBOP", 45000),
    ("ŞASE PODYE HATASIZ HASAR KAYDI SADECE 352₺ VE 754₺ MOTOR KUSURSUZ", 1106),
    ("DEĞİŞEN YOK TRAMER 1.100 TL HATASIZ", 1100),
    ("tramer kaydı 2 adet toplam 5.000 tl", 5000),
    ("Tramer 8 bin TL", 8000),
])
def test_kural_tramer_kaliplari(metin, tutar):
    k = aciklama.kural_cikar(aciklama.temizle(metin))
    assert k["tramer_tutari"] == tutar and k["hasar_kaydi"] is True


def test_tramer_sayisi_para_birimi_olmadan_alinmaz():
    k = aciklama.kural_cikar("Tramer kaydı var 2 airbag yenilendi")
    assert k["tramer_tutari"] is None and k["hasar_kaydi"] is True


@pytest.mark.parametrize("metin", ["ŞASE PODYE HATASIZ", "ÖN KAPUT TAVAN BOYASIZ", "kaput ve tavan hatasız orjinal"])
def test_parca_icin_soylenen_hatasiz_genel_beyan_degil(metin):
    k = aciklama.kural_cikar(aciklama.temizle(metin))
    assert k["boyali_parcalar"] is None and k["degisen_parcalar"] is None


def test_hasar_anlatilan_metinde_genel_beyan_gecersiz():
    k = aciklama.kural_cikar("Aracımızda DEĞİŞEN YOK BOYA 4 PARÇA SAĞ ARKA KAPI ÇAMURLUK HATASIZ BOYASIZ")
    assert k["degisen_parcalar"] == [] and k["boyali_parcalar"] is None and k["lokal_boyali_parcalar"] is None
    k = aciklama.kural_cikar("Hatasız, sol ön kapı boyalı.")
    assert k["boyali_parcalar"] is None and k["degisen_parcalar"] == []


def test_degisen_yok_degisensiz_sayilir():
    assert aciklama.kural_cikar("Aracımızda değişen yok, bakımlı.")["degisen_parcalar"] == []
    assert aciklama.kural_cikar("Değişen parça yoktur.")["degisen_parcalar"] == []


def _model(**alanlar):
    return {**{k: None for k in aciklama.ALANLAR}, "sinyaller": [], **alanlar}


def test_modelin_bos_listesi_parca_yok_demek_degil():
    metin = "EXPERTİZ AŞAĞIDAKİ ŞEMADA İŞARETLENDİĞİ GİBİDİR MOTOR YÜRÜYEN AKSAMI MASRAFSIZ"
    a = aciklama.birlestir(aciklama.kural_cikar(metin),
                           _model(boyali_parcalar=[], lokal_boyali_parcalar=[], degisen_parcalar=[]), metin)
    assert a["boyali_parcalar"] is None and a["degisen_parcalar"] is None and a["lokal_boyali_parcalar"] is None


def test_kural_beyani_model_bos_listesinde_korunur():
    metin = "Aracım hatasız, boyasız."
    a = aciklama.birlestir(aciklama.kural_cikar(metin), _model(boyali_parcalar=[], degisen_parcalar=[]), metin)
    assert a["boyali_parcalar"] == [] and a["degisen_parcalar"] == []


def test_tramer_ve_hasar_kaydinda_kural_esastir():
    metin = "HASAR KAYDI YENİ KAYITLI 45000 BİN TL VARDIR"
    a = aciklama.birlestir(aciklama.kural_cikar(metin), _model(hasar_kaydi=False, tramer_tutari=None), metin)
    assert a["hasar_kaydi"] is True and a["tramer_tutari"] == 45000


def test_modelin_hasar_kaydi_yok_demesi_tek_basina_kabul_edilmez():
    metin = "Bakımları yapıldı, temiz araç."
    a = aciklama.birlestir(aciklama.kural_cikar(metin), _model(hasar_kaydi=False, agir_hasar=False), metin)
    assert a["hasar_kaydi"] is None and a["agir_hasar"] is None


def test_modelin_metinde_gecmeyen_tramer_tutari_atilir():
    metin = "Tramer kaydı mevcut, detay için arayın."
    a = aciklama.birlestir(aciklama.kural_cikar(metin), _model(tramer_tutari=15000), metin)
    assert a["tramer_tutari"] is None and a["hasar_kaydi"] is True
    metin = "Tramer kaydı mevcut: on beş bin değil 15.000 lira"
    a = aciklama.birlestir(aciklama.kural_cikar(metin), _model(tramer_tutari=15000), metin)
    assert a["tramer_tutari"] == 15000


def test_bakim_kalemi_ve_metinde_gecmeyen_parca_atilir():
    metin = "Akü ve lastikleri yenidir. Tavanı değişmiş ve muhtelif yerlerinde boya var."
    a = aciklama.birlestir(aciklama.kural_cikar(metin),
                           _model(degisen_parcalar=["akü", "lastikler", "tavan"], boyali_parcalar=["sol ön kapı"]),
                           metin)
    assert a["degisen_parcalar"] == ["tavan"] and a["boyali_parcalar"] is None


def test_analiz_surumu_yazilir_ve_eski_surum_yeniden_analiz_edilir(session, monkeypatch):
    cagrilar = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}, cagrilar=cagrilar))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    d = aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    assert d.alanlar["surum"] == aciklama.SURUM
    d.alanlar = {**d.alanlar, "surum": 1}
    session.flush()
    aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    assert len(cagrilar) == 2
