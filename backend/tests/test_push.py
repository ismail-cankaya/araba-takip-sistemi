import json

import pytest
from fastapi.testclient import TestClient
from pywebpush import WebPushException
from sqlalchemy import func, select

from app import bildirim, push
from app.config import ayarlar
from app.db import get_session
from app.main import app
from app.models import PushAboneligi


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


class Yanit:
    def __init__(self, kod):
        self.status_code = kod


@pytest.fixture
def giden(monkeypatch):
    kayit = []

    def sahte(subscription_info, data, vapid_private_key, vapid_claims, ttl, timeout):
        if subscription_info["endpoint"].endswith("/olu"):
            raise WebPushException("gitti", response=Yanit(410))
        kayit.append({"endpoint": subscription_info["endpoint"], "veri": json.loads(data), "sub": vapid_claims["sub"]})

    monkeypatch.setattr(push, "webpush", sahte)
    return kayit


def test_anahtar_kalici(session):
    a = push.acik_anahtar(session)
    assert len(a) == 87 and push.acik_anahtar(session) == a


def test_abone_ol_tekil(session):
    push.abone_ol(session, "https://push.ornek/1", "p1", "a1")
    push.abone_ol(session, "https://push.ornek/1", "p2", "a2")
    assert session.scalar(select(func.count()).select_from(PushAboneligi)) == 1
    assert session.scalar(select(PushAboneligi)).p256dh == "p2"


def test_gonder_ve_olu_abonelik(session, giden):
    push.abone_ol(session, "https://push.ornek/olu", "p", "a")
    push.abone_ol(session, "https://push.ornek/canli", "p", "a")
    assert push.gonder(session, "Başlık", "Gövde", "/ilanlar/5") == 1
    assert giden[0]["veri"] == {"baslik": "Başlık", "govde": "Gövde", "url": "/ilanlar/5"}
    assert giden[0]["sub"] == ayarlar.vapid_konu and "@" in giden[0]["sub"]
    assert [a.endpoint for a in session.scalars(select(PushAboneligi))] == ["https://push.ornek/canli"]


def test_bildirim_push_dahil(session, giden, monkeypatch):
    monkeypatch.setattr(ayarlar, "telegram_bot_token", None)
    assert bildirim.gonder("merhaba", session) is False
    push.abone_ol(session, "https://push.ornek/canli", "p", "a")
    assert bildirim.gonder("ilk satır\nikinci", session) is True
    assert giden[0]["veri"]["baslik"] == "ilk satır" and giden[0]["veri"]["govde"] == "ikinci"


def test_api(istemci, session, giden):
    anahtar = istemci.get("/api/push/anahtar").json()["acik_anahtar"]
    assert len(anahtar) == 87
    govde = {"endpoint": "https://push.ornek/x", "keys": {"p256dh": "p", "auth": "a"}}
    assert istemci.post("/api/push/abonelik", json=govde).status_code == 204
    assert istemci.post("/api/push/deneme").json() == {"gonderilen": 1}
    assert istemci.request("DELETE", "/api/push/abonelik", json={"endpoint": "https://push.ornek/x"}).status_code == 204
    assert istemci.post("/api/push/deneme").json() == {"gonderilen": 0}
