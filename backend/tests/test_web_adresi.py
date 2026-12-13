import pytest
from fastapi.testclient import TestClient

from app import web_adresi
from app.config import ayarlar
from app.main import app


@pytest.mark.parametrize("host, beklenen", [
    ("192.168.1.29:3000", "http://192.168.1.29:3000"),
    ("10.0.0.5:3000", "http://10.0.0.5:3000"),
    ("172.20.1.2:3000", "http://172.20.1.2:3000"),
    ("100.101.2.3:3000", "http://100.101.2.3:3000"),
    ("masaustu.local:3000", "http://masaustu.local:3000"),
    ("araba.tail1234.ts.net", "https://araba.tail1234.ts.net"),
    ("127.0.0.1:3000", None),
    ("localhost:3000", None),
    ("[::1]:3000", None),
    ("kotu-site.com", None),
    ("8.8.8.8:3000", None),
    ("192.168.1.29:abc", None),
    ("", None),
    ("a b", None),
])
def test_arayuz_adresi_yalniz_yerel_ag(host, beklenen):
    assert web_adresi.arayuz_adresi(host) == beklenen


def test_ogrenilen_adres_kullanilir(session, monkeypatch):
    monkeypatch.setattr(ayarlar, "web_base_url", "http://127.0.0.1:3000")
    web_adresi.onbellegi_temizle()
    assert web_adresi.web_adresi(session) == "http://127.0.0.1:3000"
    web_adresi.ogren(session, "192.168.1.29:3000")
    web_adresi.onbellegi_temizle()
    assert web_adresi.web_adresi(session) == "http://192.168.1.29:3000"
    web_adresi.ogren(session, "localhost:3000")  # bu bilgisayardan açmak öğrenileni silmez
    web_adresi.onbellegi_temizle()
    assert web_adresi.web_adresi(session) == "http://192.168.1.29:3000"


def test_env_adresi_yerel_degilse_her_zaman_o(session, monkeypatch):
    monkeypatch.setattr(ayarlar, "web_base_url", "https://araba.tail1234.ts.net/")
    web_adresi.ogren(session, "192.168.1.29:3000")
    web_adresi.onbellegi_temizle()
    assert web_adresi.web_adresi(session) == "https://araba.tail1234.ts.net"


def test_api_web_basligindan_adresi_ogrenir(monkeypatch):
    gorulen = []
    monkeypatch.setattr(web_adresi, "arka_planda_ogren", gorulen.append)
    istemci = TestClient(app)
    istemci.get("/api/yok-boyle-bir-yol", headers={"X-Arayuz-Adresi": "192.168.1.29:3000"})
    istemci.get("/api/yok-boyle-bir-yol")
    assert gorulen == ["192.168.1.29:3000"]
