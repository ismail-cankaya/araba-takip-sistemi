import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import aciklama
from app.db import get_session
from app.main import app
from app.models import AciklamaSurumu, IlanDetayi
from tests.yardimci import SIMDI, ilan_ekle

METIN = ("Aracım 2014 model, 168.000 km. Sol ön çamurluk lokal boyalı, kaput değişen. "
         "12.500 TL tramer kaydı var. Takas olmaz. Bilgi için 0532 123 45 67 arayın, ali@ornek.com")


OZET = "Araç 168.000 km'de; kaput değişmiş, sol ön çamurluk lokal boyalı ve 12.500 TL tramer kaydı var."


def ollama_sahte(icerik: dict | str, durum: int = 200, cagrilar: list | None = None, ozet: str | None = OZET,
                 ozetler: list | None = None):
    """Sahte Ollama: şemalı (format) istekler `icerik`i, özet istekleri `ozet`i döndürür. `cagrilar` yalnızca
    şemalı istekleri, `ozetler` yalnızca özet isteklerini toplar. ozet=None: özet isteği 500 döner."""
    def isle(istek: httpx.Request):
        govde_istek = json.loads(istek.content)
        if "format" not in govde_istek:
            if ozetler is not None:
                ozetler.append(govde_istek)
            if ozet is None or durum != 200:
                return httpx.Response(500, json={"error": "yok"})
            return httpx.Response(200, json={"message": {"role": "assistant", "content": ozet}})
        if cagrilar is not None:
            cagrilar.append(govde_istek)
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


def test_api_ham_metin_ve_ozet_ayri_saklanir(istemci, session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    ilan = ilan_ekle(session, 37192113, fiyat=400000)
    r = istemci.post("/api/aciklamalar", json={
        "kaynak": "arabam", "sayfa_url": "https://www.arabam.com/ilan/x/37192113", "metin": METIN})
    assert r.status_code == 200, r.text
    assert r.json()["alanlar"]["tramer_tutari"] == 12500
    k = session.scalar(select(AciklamaSurumu))
    assert k.ham_metin == METIN  # orijinal metin hiç değiştirilmeden
    assert k.ai_ozet == OZET and k.ai_ozet_kaynak.startswith("ollama:")
    # analiz kaydına ham metin girmez
    d = session.scalar(select(IlanDetayi))
    assert "0532" not in json.dumps([d.alanlar, d.bulgular], ensure_ascii=False)
    a = istemci.get(f"/api/ilanlar/{ilan.id}").json()["aciklama"]
    assert a["alanlar"]["takas"] is False and a["ham_metin"] == METIN and a["ozet"] == OZET
    assert a["surum_sayisi"] == 1
    tramer = [b for b in a["bulgular"] if b["tur"] == "tramer"][0]
    assert tramer["deger"] == 12500 and tramer["alinti"] in METIN and "0532" not in tramer["alinti"]


def test_ollama_kapaliyken_ham_metin_yine_saklanir_ozet_sonra_uretilir(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte("x", durum=500))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    d = aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    k = session.scalar(select(AciklamaSurumu))
    assert d.durum == "hata" and k.ham_metin == METIN and k.ai_ozet is None
    assert [b["tur"] for b in d.bulgular if b["tur"] == "tramer"] == ["tramer"]  # kurallar yine çalışır
    ozetler = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}, ozetler=ozetler))
    aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    assert session.scalar(select(AciklamaSurumu)).ai_ozet == OZET and len(ozetler) == 1
    aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    assert len(ozetler) == 1  # özet varsa yeniden üretilmez


def test_ozet_hatasi_analizi_bozmaz(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}, ozet=None))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    assert aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI).durum == "tamam"
    assert session.scalar(select(AciklamaSurumu)).ai_ozet is None


def test_ozete_telefon_ve_eposta_gitmez(session, monkeypatch):
    ozetler = []
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}, ozetler=ozetler))
    aciklama.analiz_et(session, ilan_ekle(session, 1, fiyat=400000), METIN, simdi=SIMDI)
    giden = json.dumps(ozetler, ensure_ascii=False)
    assert "0532" not in giden and "ali@" not in giden and "[telefon]" in giden


def test_degisen_aciklama_yeni_surum_acar_eskisi_kalir(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    ilan = ilan_ekle(session, 1, fiyat=400000)
    aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    aciklama.analiz_et(session, ilan, METIN, simdi=SIMDI)
    yeni = "Aracım hatasız boyasız, tramer kaydı yoktur."
    aciklama.analiz_et(session, ilan, yeni, simdi=SIMDI)
    surumler = list(session.scalars(select(AciklamaSurumu).order_by(AciklamaSurumu.id)))
    assert [s.ham_metin for s in surumler] == [METIN, yeni]
    b = aciklama.aciklama_bilgisi(session, ilan.id)
    assert b["ham_metin"] == yeni and b["surum_sayisi"] == 2


def test_satir_sonlari_ham_metinde_ve_alintida_korunur(session, monkeypatch):
    monkeypatch.setattr(aciklama, "ollama_istemcisi", lambda: ollama_sahte({}))
    metin = "Araç bilgileri\nTramer: 5.000 TL\nKaput boyalı\n\n\n\nAli Bey 0532 123 45 67"
    d = aciklama.analiz_et(session, ilan_ekle(session, 1, fiyat=400000), metin, simdi=SIMDI)
    assert session.scalar(select(AciklamaSurumu)).ham_metin == metin
    assert {b["alinti"] for b in d.bulgular} >= {"Tramer: 5.000 TL", "Kaput boyalı"}
    assert aciklama.temizle_satirli(metin) == "Araç bilgileri\nTramer: 5.000 TL\nKaput boyalı\n\nAli Bey [telefon]"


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
    assert a["degisen_parcalar"] in (None, ["sağ ön kapı"])  # yalnızca anlatılan parça, genel beyan değil
    assert a["boyali_parcalar"] is None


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
    assert k["boyali_parcalar"] == ["sol ön kapı"] and k["degisen_parcalar"] == []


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
