import pytest
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi.testclient import TestClient

from app.db import get_session
from app.main import app
from app.models import Arama
from app.zamanlayici import hatirlatmalari_yenile
from tests.ornekler import arabam_lpg, arabam_sayfa

TEST_ARAMASI = {
    "ad": "LPG ≤500k",
    "filtreler": {"yakitlar": ["benzin_lpg"], "yil_min": 2008, "fiyat_max": 500000, "km_max": 220000},
    "linkler": {"sahibinden": ["https://www.sahibinden.com/otomobil-benzin-lpg?a5_max=220000"]},
}
TEST_LINKI = (
    "https://www.arabam.com/ikinci-el/otomobil?minYear=2008&maxkm=220000&maxPrice=500000"
    "&fuel=LPG&sort=startedAt.desc&take=50"
)


@pytest.fixture
def istemci(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def arama_id(istemci):
    r = istemci.post("/api/aramalar", json=TEST_ARAMASI)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def kaydet(istemci, arama_id, dokumanlar):
    r = istemci.post("/api/yakalamalar", json={
        "arama_id": arama_id, "kaynak": "arabam", "sayfa_url": TEST_LINKI, "veri": arabam_sayfa(dokumanlar),
    })
    assert r.status_code == 200, r.text
    return r.json()


def test_saglik(istemci):
    assert istemci.get("/api/saglik").json() == {"durum": "ok"}


def test_arama_crud(istemci, arama_id):
    a = istemci.get(f"/api/aramalar/{arama_id}").json()
    assert a["arabam_linkleri"] == [TEST_LINKI]
    assert a["saatler"] == ["09:00", "20:00"]
    assert a["bildirim"] is True and a["aktif"] is True
    assert a["yerel_filtreler"] == []
    assert a["son_kayit"] is None and a["ilan_sayisi"] == 0

    r = istemci.put(f"/api/aramalar/{arama_id}", json={**TEST_ARAMASI, "ad": "Yeni ad", "linkler": {"arabam_ozel": ["https://www.arabam.com/ozel"]}})
    assert r.json()["ad"] == "Yeni ad"
    assert r.json()["arabam_linkleri"] == ["https://www.arabam.com/ozel"]
    assert [x["id"] for x in istemci.get("/api/aramalar").json()] == [arama_id]

    assert istemci.delete(f"/api/aramalar/{arama_id}").status_code == 204
    assert istemci.get(f"/api/aramalar/{arama_id}").status_code == 404


def test_gecersiz_saat_reddedilir(istemci):
    r = istemci.post("/api/aramalar", json={**TEST_ARAMASI, "saatler": ["25:00"]})
    assert r.status_code == 422


def test_eslesen_arama(istemci, arama_id):
    def es(url):
        return istemci.get("/api/aramalar/eslesen", params={"url": url}).json()["arama_id"]

    assert es(TEST_LINKI + "&page=2") == arama_id
    assert es("https://www.sahibinden.com/otomobil-benzin-lpg?a5_max=220000&pagingOffset=20") == arama_id
    assert es("https://www.arabam.com/ikinci-el/otomobil?fuel=Dizel") is None


def test_yakalama_uca_uca(istemci, arama_id):
    s = kaydet(istemci, arama_id, [arabam_lpg(1, fiyat=450000), arabam_lpg(2)])
    assert (s["durum"], s["okunan"], s["yeni"]) == ("tamam", 2, 2)

    liste = istemci.get("/api/ilanlar", params={"arama_id": arama_id}).json()
    assert liste["toplam"] == 2
    assert all(o["yeni"] for o in liste["ogeler"])

    s = kaydet(istemci, arama_id, [arabam_lpg(1, fiyat=430000), arabam_lpg(2)])
    assert (s["yeni"], s["fiyat_degisen"], s["dusen"]) == (0, 1, 1)

    ogeler = istemci.get("/api/ilanlar", params={"arama_id": arama_id, "siralama": "dusus"}).json()["ogeler"]
    assert ogeler[0]["kaynak_ilan_no"] == "1"
    assert ogeler[0]["dusus_yuzde"] == 4.4
    assert (ogeler[0]["ilk_fiyat"], ogeler[0]["onceki_fiyat"], ogeler[0]["son_fiyat"]) == (450000, 450000, 430000)

    a = istemci.get(f"/api/aramalar/{arama_id}").json()
    assert a["son_kayit"] is not None and a["ilan_sayisi"] == 2
    kayitlar = istemci.get("/api/yakalamalar", params={"arama_id": arama_id}).json()
    assert len(kayitlar) == 2 and kayitlar[0]["arama_adi"] == "LPG ≤500k"


def test_bilinmeyen_arama_404(istemci):
    r = istemci.post("/api/yakalamalar", json={"arama_id": 999999, "kaynak": "arabam", "sayfa_url": "x", "veri": {}})
    assert r.status_code == 404


def test_filtre_disi_listede_yok(istemci, arama_id):
    kaydet(istemci, arama_id, [arabam_lpg(1), arabam_lpg(2, yil=2005)])
    liste = istemci.get("/api/ilanlar", params={"arama_id": arama_id}).json()
    assert [o["kaynak_ilan_no"] for o in liste["ogeler"]] == ["1"]


def test_ilgilenmiyorum_gizlenir(istemci, arama_id):
    kaydet(istemci, arama_id, [arabam_lpg(1), arabam_lpg(2)])
    ilan_id = istemci.get("/api/ilanlar").json()["ogeler"][0]["id"]
    r = istemci.patch(f"/api/ilanlar/{ilan_id}", json={"ilgilenmiyorum": True})
    assert r.json()["ilgilenmiyorum"] is True
    assert ilan_id not in [o["id"] for o in istemci.get("/api/ilanlar").json()["ogeler"]]
    hepsi = istemci.get("/api/ilanlar", params={"ilgilenmiyorum_gizle": False}).json()["ogeler"]
    assert ilan_id in [o["id"] for o in hepsi]


def test_sadece_takip(istemci, arama_id):
    kaydet(istemci, arama_id, [arabam_lpg(1), arabam_lpg(2)])
    ilan_id = istemci.get("/api/ilanlar").json()["ogeler"][1]["id"]
    istemci.patch(f"/api/ilanlar/{ilan_id}", json={"takip": True})
    takip = istemci.get("/api/ilanlar", params={"sadece_takip": True}).json()["ogeler"]
    assert [o["id"] for o in takip] == [ilan_id]


def test_ilan_detay_fiyat_gecmisi(istemci, arama_id):
    kaydet(istemci, arama_id, [arabam_lpg(1, fiyat=450000)])
    kaydet(istemci, arama_id, [arabam_lpg(1, fiyat=430000)])
    ilan_id = istemci.get("/api/ilanlar").json()["ogeler"][0]["id"]
    istemci.patch(f"/api/ilanlar/{ilan_id}", json={"notu": "aradım, cumartesi bakılacak"})
    d = istemci.get(f"/api/ilanlar/{ilan_id}").json()
    assert [f["fiyat"] for f in d["fiyat_gecmisi"]] == [450000, 430000]
    assert d["aramalar"] == [{"id": arama_id, "ad": "LPG ≤500k"}]
    assert d["notu"] == "aradım, cumartesi bakılacak"


def test_meta(istemci):
    m = istemci.get("/api/meta").json()
    assert len(m["iller"]) == 81
    assert {"ad": "İstanbul", "anahtar": "istanbul"} in m["iller"]
    assert "benzin_lpg" in [y["anahtar"] for y in m["yakitlar"]]
    assert "Sedan" in m["kasalar"]


def test_meta_markalar_veritabanindan(istemci, arama_id):
    kaydet(istemci, arama_id, [arabam_lpg(1)])
    m = istemci.get("/api/meta").json()
    assert {"ad": "Renault", "anahtar": "renault"} in m["markalar"]
    assert {"ad": "Clio", "anahtar": "clio"} in m["modeller"]["renault"]


def _arama(id_, aktif=True, bildirim=True, saatler=("09:00", "20:00")):
    return Arama(id=id_, ad=f"a{id_}", filtreler={}, linkler={}, saatler=list(saatler), aktif=aktif, bildirim=bildirim)


def test_hatirlatma_isleri():
    sch = BackgroundScheduler(timezone="Europe/Istanbul")
    isler = hatirlatmalari_yenile(sch, [_arama(1), _arama(2, saatler=["07:30"])])
    assert sorted(isler) == ["hatirlatma-1-0900", "hatirlatma-1-2000", "hatirlatma-2-0730"]
    isler = hatirlatmalari_yenile(sch, [_arama(2, saatler=["07:30"])])
    assert isler == ["hatirlatma-2-0730"]
    assert [j.id for j in sch.get_jobs()] == ["hatirlatma-2-0730"]


def test_pasif_arama_hatirlatmasiz():
    sch = BackgroundScheduler(timezone="Europe/Istanbul")
    assert hatirlatmalari_yenile(sch, [_arama(1, aktif=False), _arama(2, bildirim=False)]) == []


def test_link_onizleme(istemci):
    r = istemci.post("/api/aramalar/onizleme", json={"filtreler": {**TEST_ARAMASI["filtreler"], "iller": ["ankara"]}})
    assert r.json() == {"arabam_linkleri": [TEST_LINKI], "yerel_filtreler": ["iller"]}


def test_iller_alfabetik(istemci):
    adlar = [i["ad"] for i in istemci.get("/api/meta").json()["iller"]]
    assert adlar[:3] == ["Adana", "Adıyaman", "Afyonkarahisar"]
    assert adlar.index("Isparta") < adlar.index("İstanbul") < adlar.index("İzmir") < adlar.index("Kahramanmaraş")
    assert adlar.index("Mersin") > adlar.index("Mardin")


def test_api_firsat_siralamasi_ve_degerleme(istemci, session):
    from app import degerleme
    from tests.yardimci import ilan_ekle, pazar_ekle, sentetik_fiyat

    pazar_ekle(session, 35)
    ucuz = ilan_ekle(session, 1, yil=2015, km=120000, fiyat=int(sentetik_fiyat(2015, 120000) * 0.7))
    degerleme.degerle(session)
    ogeler = istemci.get("/api/ilanlar?siralama=firsat").json()["ogeler"]
    assert ogeler[0]["id"] == ucuz.id
    assert ogeler[0]["sapma_yuzde"] < -20 and ogeler[0]["adil_deger"] > ucuz.son_fiyat
    d = istemci.get(f"/api/ilanlar/{ucuz.id}").json()
    assert d["degerleme"]["orneklem"] >= 35 and "çok altında" in d["degerleme"]["uyari"]
    assert d["degerleme_yetersiz"] is None


def test_api_degerleme_yetersiz(istemci, session):
    from tests.yardimci import ilan_ekle

    i = ilan_ekle(session, 1, fiyat=400000)
    d = istemci.get(f"/api/ilanlar/{i.id}").json()
    assert d["degerleme"] is None
    assert d["degerleme_yetersiz"] == {"orneklem": 1, "gereken": 30}


def test_yakalama_sonrasi_degerleme_guncellenir(istemci, arama_id, monkeypatch):
    from app.config import ayarlar

    monkeypatch.setattr(ayarlar, "degerleme_min_ornek", 3)
    kaydet(istemci, arama_id, [arabam_lpg(n, fiyat=400000 + n * 10000, yil=2010 + n) for n in range(1, 5)])
    ogeler = istemci.get("/api/ilanlar").json()["ogeler"]
    assert all(o["adil_deger"] for o in ogeler)


def test_gece_degerleme_isi():
    from app import zamanlayici

    sch = BackgroundScheduler(timezone="Europe/Istanbul")
    zamanlayici.gece_isini_kur(sch)
    is_ = sch.get_job("degerleme-gece")
    assert is_ is not None and "hour='4'" in str(is_.trigger)


def test_degerleme_hatasi_kaydi_bozmaz(istemci, arama_id, monkeypatch):
    from app import degerleme

    def patla(*a, **k):
        raise ValueError("SVD did not converge")

    monkeypatch.setattr(degerleme, "degerle", patla)
    s = kaydet(istemci, arama_id, [arabam_lpg(1)])
    assert s["durum"] == "tamam" and s["yeni"] == 1
    assert istemci.get("/api/ilanlar").json()["toplam"] == 1


def _uc_ilan(session):
    from datetime import datetime, timedelta, timezone

    from tests.yardimci import ilan_ekle

    simdi = datetime.now(timezone.utc)
    once = simdi - timedelta(days=3)
    yeni = ilan_ekle(session, 1, fiyat=400000, ilk=simdi, gorulme=simdi, il="İzmir")
    dusen = ilan_ekle(session, 2, fiyat=450000, ilk=once, gorulme=simdi,
                      fiyatlar=[(once, 500000), (simdi - timedelta(days=1), 450000)])
    sabit = ilan_ekle(session, 3, fiyat=300000, ilk=once, gorulme=simdi, marka="Fiat", model="Egea")
    return yeni, dusen, sabit


def test_ilan_durum_filtresi(istemci, session):
    from app import degerleme
    from tests.yardimci import ilan_ekle, pazar_ekle, sentetik_fiyat

    yeni, dusen, _ = _uc_ilan(session)
    r = istemci.get("/api/ilanlar?durum=yeni").json()
    assert [i["id"] for i in r["ogeler"]] == [yeni.id] and r["toplam"] == 1
    r = istemci.get("/api/ilanlar?durum=dusen").json()
    assert [i["id"] for i in r["ogeler"]] == [dusen.id] and r["toplam"] == 1

    pazar_ekle(session, 35)
    ucuz = ilan_ekle(session, 9, yil=2015, km=120000, fiyat=int(sentetik_fiyat(2015, 120000) * 0.7))
    degerleme.degerle(session)
    r = istemci.get("/api/ilanlar?durum=firsat&adet=200").json()
    assert ucuz.id in [i["id"] for i in r["ogeler"]]
    assert r["toplam"] == len(r["ogeler"]) and all(i["sapma_yuzde"] <= -8 for i in r["ogeler"])
    assert istemci.get("/api/ilanlar?durum=xyz").status_code == 422


def test_ilan_metin_aramasi(istemci, session):
    yeni, _, sabit = _uc_ilan(session)
    r = istemci.get("/api/ilanlar?q=izmir").json()
    assert [i["id"] for i in r["ogeler"]] == [yeni.id] and r["toplam"] == 1
    assert [i["id"] for i in istemci.get("/api/ilanlar?q=İZMİR").json()["ogeler"]] == [yeni.id]
    assert len(istemci.get("/api/ilanlar?q=clio").json()["ogeler"]) == 2
    assert [i["id"] for i in istemci.get("/api/ilanlar?q=EGEA").json()["ogeler"]] == [sabit.id]
    assert [i["id"] for i in istemci.get("/api/ilanlar?q= 3 ").json()["ogeler"]] == [sabit.id]
    for joker in ("%25", "_", "%25_"):
        assert istemci.get(f"/api/ilanlar?q={joker}").json()["toplam"] == 0, joker


def test_ilanlar_marka_model_yil_filtresi(istemci, session):
    from tests.yardimci import ilan_ekle
    ilan_ekle(session, 1, fiyat=400000)
    ilan_ekle(session, 2, fiyat=410000)
    ilan_ekle(session, 3, fiyat=300000, yil=2010)
    ilan_ekle(session, 4, fiyat=500000, marka="Fiat", model="Egea")

    def toplam(**p):
        return istemci.get("/api/ilanlar", params=p).json()["toplam"]

    assert toplam(marka_anahtar="renault", model_anahtar="clio") == 3
    assert toplam(marka_anahtar="renault", model_anahtar="clio", yil=2010) == 1
    assert toplam(marka_anahtar="fiat") == 1
    assert toplam() == 4


def test_ilanlar_detay_eksik_isareti(istemci, session):
    from tests.yardimci import ilan_ekle
    tam = ilan_ekle(session, 1, fiyat=400000)
    eksik = ilan_ekle(session, 2, fiyat=410000, detay_zamani=None)
    liste = {i["id"]: i["detay_eksik"] for i in istemci.get("/api/ilanlar").json()["ogeler"]}
    assert liste == {tam.id: False, eksik.id: True}
    assert istemci.get(f"/api/ilanlar/{eksik.id}").json()["detay_eksik"] is True
