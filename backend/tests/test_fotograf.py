import base64
import io
import json
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select

from app import fotograf
from app.db import get_session
from app.main import app
from app.models import IlanFotografi
from tests.yardimci import SIMDI, ilan_ekle

ORNEK = Path(__file__).parent / "ornekler_tarama"


def jpeg(renk=(200, 0, 0), boyut=(1920, 1080)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", boyut, renk).save(b, "JPEG")
    return b.getvalue()


def indirici(adresler: dict[str, bytes | int], cagrilar: list | None = None):
    """Sahte CDN: adres -> içerik ya da HTTP durum kodu."""
    def isle(istek: httpx.Request):
        if cagrilar is not None:
            cagrilar.append(str(istek.url))
        v = adresler.get(str(istek.url), 404)
        return httpx.Response(v) if isinstance(v, int) else httpx.Response(200, content=v)
    return httpx.Client(transport=httpx.MockTransport(isle))


def gorsel_model(siniflar: dict[str, str], okumalar: dict[str, dict] | None = None, cagrilar: list | None = None,
                 durum: int = 200, oturum=None, islem_durumlari: list | None = None):
    """Sahte görsel model. Görseli renginden tanır: siniflar = {renk_anahtarı: sınıf}, okumalar = {renk: cevap}."""
    def isle(istek: httpx.Request):
        g = json.loads(istek.content)
        if islem_durumlari is not None:
            islem_durumlari.append(oturum.in_transaction())
        if durum != 200:
            return httpx.Response(durum, json={"error": "kapalı"})
        resim = Image.open(io.BytesIO(base64.b64decode(g["messages"][-1]["images"][0])))
        anahtar = "%02x%02x%02x" % tuple(round(v / 50) * 50 for v in resim.convert("RGB").getpixel((5, 5)))
        tur = "sinif" if "sinif" in g["format"]["properties"] else "oku"
        if cagrilar is not None:
            cagrilar.append((tur, anahtar, max(resim.size), g["model"]))
        cevap = {"sinif": siniflar.get(anahtar, "dis")} if tur == "sinif" else (okumalar or {}).get(anahtar, {})
        return httpx.Response(200, json={"message": {"role": "assistant", "content": json.dumps(cevap)}})
    return httpx.Client(transport=httpx.MockTransport(isle))


KIRMIZI, YESIL, MAVI, GRI = "c80000", "00c800", "0000c8", "969696"
RENK = {KIRMIZI: (200, 0, 0), YESIL: (0, 200, 0), MAVI: (0, 0, 200), GRI: (150, 150, 150)}


def ilan_fotolu(session, adet=3):
    ilan = ilan_ekle(session, 43888669, fiyat=400000)
    adresler = [f"https://cdn.ornek/{i}.jpg" for i in range(adet)]
    fotograf.liste_kaydet(session, ilan, adresler, SIMDI)
    return ilan, adresler


# --- adresler ---

def test_arabam_foto_adresleri_ilanin_kendisinden_ve_buyuk_boyutta():
    html = (ORNEK / "arabam_fotograflar.html").read_text(encoding="utf-8")
    a = fotograf.foto_adresleri("arabam", html, "43888669")
    taban = "https://arbstorage.mncdn.com/ilanfotograflari/2026/09/10/43888669/"
    assert a == [taban + "da3ae7be-396f-4441-a4c3-2ad796c00217_image_for_silan_43888669_1920x1080.jpg",
                 taban + "360a7627-baa7-4cb6-8454-f3fd46124595_image_for_silan_43888669_1920x1080.jpg",
                 taban + "e585f3b1-35c2-4be0-8b7a-294c1a807c6a_image_for_silan_43888669_1920x1080.jpg"]
    assert fotograf.foto_adresleri("arabam", html, "99999999") == []


def test_sahibinden_foto_adresleri_en_buyuk_surum_secilir():
    html = ('<img src="https://i0.shbdn.com/photos/51/14/70/thmb_1351511470abc.jpg">'
            '<img data-src="https://i0.shbdn.com/photos/51/14/70/x5_1351511470abc.jpg">'
            '<img src="https://i0.shbdn.com/photos/51/14/70/thmb_1351511470def.jpg">'
            '<img src="https://i0.shbdn.com/photos/11/22/33/thmb_1111111111zzz.jpg">')
    assert fotograf.foto_adresleri("sahibinden", html, "1351511470") == [
        "https://i0.shbdn.com/photos/51/14/70/x5_1351511470abc.jpg",
        "https://i0.shbdn.com/photos/51/14/70/thmb_1351511470def.jpg"]


def test_foto_sayisi_sinirli():
    html = "".join(f'<img src="https://i0.shbdn.com/photos/1/x5_42{i:03d}.jpg">' for i in range(80))
    assert len(fotograf.foto_adresleri("sahibinden", html, "42")) == fotograf.EN_COK_FOTO


def test_liste_kaydet_yeni_kalan_ve_kaldirilan(session):
    ilan = ilan_ekle(session, 1, fiyat=1)
    fotograf.liste_kaydet(session, ilan, ["a", "b"], SIMDI)
    fotograf.liste_kaydet(session, ilan, ["b", "c"], SIMDI)
    satirlar = {f.url: f for f in session.scalars(select(IlanFotografi))}
    assert {u: (f.aktif, f.sira, f.durum) for u, f in satirlar.items()} == {
        "a": (False, 0, "bekliyor"), "b": (True, 0, "bekliyor"), "c": (True, 1, "bekliyor")}
    fotograf.liste_kaydet(session, ilan, [], SIMDI)  # liste okunamadıysa mevcut kayıtlar bozulmaz
    assert all(f.aktif for f in session.scalars(select(IlanFotografi)) if f.url != "a")


# --- analiz ---

def _calistir(session, monkeypatch, ilan, cdn, siniflar, okumalar=None, cagrilar=None, **kw):
    monkeypatch.setattr(fotograf, "indirme_istemcisi", lambda: indirici(cdn))
    monkeypatch.setattr(fotograf, "gorsel_istemcisi", lambda: gorsel_model(siniflar, okumalar, cagrilar, **kw))
    return fotograf.analiz_et(session, ilan.id, simdi=SIMDI)


def test_siniflandirma_ve_belge_okuma(session, monkeypatch):
    ilan, a = ilan_fotolu(session)
    cdn = {a[0]: jpeg(RENK[KIRMIZI]), a[1]: jpeg(RENK[YESIL]), a[2]: jpeg(RENK[MAVI])}
    okumalar = {
        YESIL: {"parcalar": {"kaput": "boyali", "tavan": "degisen", "sol_on_camurluk": "lokal_boyali",
                             "sag_on_kapi": "orijinal", "on_tampon": "belirsiz", "bagaj": "orijinal",
                             "sol_on_kapi": "orijinal"}},
        MAVI: {"hasar_kaydi_yok": False, "kayitlar": [
            {"tarih": "12.03.2021", "tutar_tl": 650.68}, {"tarih": "2022-05-01", "tutar_tl": 553.21},
            {"tarih": None, "tutar_tl": -5}, {"tarih": "bozuk", "tutar_tl": 99_000_000}],
            "sasi_no": "VF1XXXXXXXX", "plaka": "34 ABC 123"},
    }
    cagrilar = []
    sonuc = _calistir(session, monkeypatch, ilan, cdn, {YESIL: "ekspertiz_raporu", MAVI: "tramer_ekrani"},
                      okumalar, cagrilar)
    assert sonuc == {"analiz_edilen": 3, "hatali": 0, "kalan": 0}
    f = {x.url: x for x in session.scalars(select(IlanFotografi))}
    assert f[a[0]].sinif == "dis" and f[a[0]].okuma is None and f[a[0]].durum == "tamam"
    assert f[a[1]].okuma == {"parcalar": {"kaput": "boyali", "tavan": "degisen", "sol_on_camurluk": "lokal",
                                          "sag_on_kapi": "orijinal", "bagaj": "orijinal", "sol_on_kapi": "orijinal"},
                             "okunabilir": True}
    assert f[a[2]].okuma == {"kayitlar": [{"tarih": "2021-03-12", "tutar": 650.68},
                                          {"tarih": "2022-05-01", "tutar": 553.21}],
                             "toplam": 1203.89, "hasar_kaydi_yok": False, "okunabilir": True}
    assert "VF1" not in json.dumps([x.okuma for x in f.values()])  # şasi no ve plaka saklanmaz
    # sınıflandırma küçük, belge okuma büyük çözünürlükte; görsel model kullanılır
    assert [(t, k, b) for t, k, b, _ in cagrilar] == [
        ("sinif", KIRMIZI, 512), ("sinif", YESIL, 512), ("oku", YESIL, 1536), ("sinif", MAVI, 512), ("oku", MAVI, 1536)]
    assert {m for *_, m in cagrilar} == {fotograf.ayarlar.ollama_gorsel_model}


def test_az_parca_okunan_ekspertiz_okunamadi_sayilir(session, monkeypatch):
    ilan, a = ilan_fotolu(session, 1)
    _calistir(session, monkeypatch, ilan, {a[0]: jpeg(RENK[YESIL])}, {YESIL: "ekspertiz_raporu"},
              {YESIL: {"parcalar": {"kaput": "boyali", "tavan": "belirsiz", "bilinmeyen_parca": "degisen"}}})
    assert session.scalar(select(IlanFotografi)).okuma == {"parcalar": {"kaput": "boyali"}, "okunabilir": False}


def test_hepsi_degisen_okunan_ekspertiz_supheli():
    o = fotograf._ekspertiz({"parcalar": {p: "degisen" for p in fotograf.PARCALAR}})
    assert o["okunabilir"] is False and "değişen" in o["supheli"]
    assert fotograf._ekspertiz({"parcalar": {"kaput": "degisen", "tavan": "degisen", "bagaj": "boyali",
                                             "on_tampon": "orijinal"}})["okunabilir"] is True


def test_indirme_hatasi_digerlerini_durdurmaz_ve_tekrar_denenir(session, monkeypatch):
    ilan, a = ilan_fotolu(session, 2)
    sonuc = _calistir(session, monkeypatch, ilan, {a[1]: jpeg()}, {})
    assert sonuc == {"analiz_edilen": 1, "hatali": 1, "kalan": 0}
    f = {x.url: x for x in session.scalars(select(IlanFotografi))}
    assert f[a[0]].durum == "hata" and "404" in f[a[0]].hata and f[a[1]].durum == "tamam"
    cagrilar = []
    _calistir(session, monkeypatch, ilan, {a[0]: jpeg(), a[1]: jpeg()}, {}, cagrilar=cagrilar)
    assert len(cagrilar) == 1 and session.get(IlanFotografi, f[a[0]].id).durum == "tamam"


def test_model_kapaliysa_durur_kalanlar_bekler(session, monkeypatch):
    ilan, a = ilan_fotolu(session, 3)
    sonuc = _calistir(session, monkeypatch, ilan, {u: jpeg() for u in a}, {}, durum=500)
    assert sonuc["analiz_edilen"] == 0 and sonuc["kalan"] == 3
    assert {x.durum for x in session.scalars(select(IlanFotografi))} == {"bekliyor"}


def test_bozuk_goruntu_hata(session, monkeypatch):
    ilan, a = ilan_fotolu(session, 1)
    _calistir(session, monkeypatch, ilan, {a[0]: b"<html>degil</html>"}, {})
    assert session.scalar(select(IlanFotografi)).durum == "hata"


def test_model_beklerken_islem_acik_kalmaz(session, monkeypatch):
    ilan, a = ilan_fotolu(session, 2)
    durumlar = []
    _calistir(session, monkeypatch, ilan, {u: jpeg() for u in a}, {}, oturum=session, islem_durumlari=durumlar)
    assert durumlar == [False, False]


def test_fotograflar_diske_yazilmaz(session, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    ilan, a = ilan_fotolu(session, 1)
    _calistir(session, monkeypatch, ilan, {a[0]: jpeg()}, {})
    assert list(tmp_path.iterdir()) == []


def test_ozet(session, monkeypatch):
    ilan, a = ilan_fotolu(session, 3)
    _calistir(session, monkeypatch, ilan, {a[0]: jpeg(RENK[KIRMIZI]), a[1]: jpeg(RENK[YESIL])},
              {YESIL: "ekspertiz_raporu"},
              {YESIL: {"parcalar": {k: "orijinal" for k in ["kaput", "tavan", "bagaj", "on_tampon"]}}})
    o = fotograf.ozet(session, ilan.id)
    assert o["toplam"] == 3 and o["analiz_edilen"] == 2 and o["hatali"] == 1 and o["bekleyen"] == 0
    assert o["siniflar"] == {"dis": 1, "ekspertiz_raporu": 1} and o["calisiyor"] is False
    assert [e["sira"] for e in o["ekspertiz"]] == [1] and o["tramer"] == []
    assert fotograf.ozet(session, ilan_ekle(session, 2, fiyat=1).id) is None


# --- API ---

@pytest.fixture
def istemci(session, monkeypatch):
    @contextmanager
    def oturum():
        yield session
    monkeypatch.setattr(fotograf, "oturum_ac", oturum)
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api_analiz_baslatir_ve_detayda_gorunur(istemci, session, monkeypatch):
    ilan, a = ilan_fotolu(session, 1)
    monkeypatch.setattr(fotograf, "indirme_istemcisi", lambda: indirici({a[0]: jpeg(RENK[MAVI])}))
    monkeypatch.setattr(fotograf, "gorsel_istemcisi", lambda: gorsel_model(
        {MAVI: "tramer_ekrani"}, {MAVI: {"hasar_kaydi_yok": False, "kayitlar": [{"tarih": "01.02.2020", "tutar_tl": 4500}]}}))
    r = istemci.post(f"/api/ilanlar/{ilan.id}/fotograflar/analiz")
    assert r.status_code == 202, r.text
    f = istemci.get(f"/api/ilanlar/{ilan.id}").json()["fotograflar"]
    assert f["analiz_edilen"] == 1 and f["tramer"][0]["okuma"]["toplam"] == 4500


def test_api_foto_listesi_yoksa_409(istemci, session):
    ilan = ilan_ekle(session, 5, fiyat=1)
    r = istemci.post(f"/api/ilanlar/{ilan.id}/fotograflar/analiz")
    assert r.status_code == 409 and "detay" in r.json()["detail"]
    assert istemci.get(f"/api/ilanlar/{ilan.id}").json()["fotograflar"] is None


def test_api_ayni_anda_ikinci_analiz_409(istemci, session, monkeypatch):
    ilan, _ = ilan_fotolu(session, 1)
    monkeypatch.setattr(fotograf, "_calisan", {ilan.id})
    assert istemci.post(f"/api/ilanlar/{ilan.id}/fotograflar/analiz").status_code == 409
