from dataclasses import replace

from app.filtreler import AramaFiltreleri, IlanVerisi, filtre_disi_nedenleri


def ilan(**degisiklik) -> IlanVerisi:
    temel = IlanVerisi(
        kaynak="arabam",
        kaynak_ilan_no="1",
        url="https://www.arabam.com/ilan/x/1",
        model_adi="Fiat Egea 1.4 Fire",
        marka="Fiat",
        model="Egea",
        seri="1.4 Fire",
        yil=2010,
        km=180000,
        fiyat=450000,
        yakit="benzin_lpg",
        vites="duz",
        kasa=None,
        renk="Beyaz",
        il="Ankara",
        ilce="Çankaya",
        satici_tipi="sahibinden",
        resim_url=None,
        ilan_tarihi=None,
    )
    return replace(temel, **degisiklik)


TEST_ARAMASI = AramaFiltreleri(
    yakitlar=["benzin_lpg"], yil_min=2008, fiyat_max=500000, km_max=220000
)


def test_test_aramasi_eslesir():
    assert filtre_disi_nedenleri(ilan(), TEST_ARAMASI) == []
    assert filtre_disi_nedenleri(ilan(yil=2005), TEST_ARAMASI) == ["yil"]
    assert filtre_disi_nedenleri(ilan(fiyat=520000), TEST_ARAMASI) == ["fiyat"]
    assert filtre_disi_nedenleri(ilan(km=230000, yakit="dizel"), TEST_ARAMASI) == ["km", "yakit"]


def test_bilinmeyen_deger_elemez():
    f = AramaFiltreleri(renkler=["beyaz"], iller=["izmir"])
    assert filtre_disi_nedenleri(ilan(renk=None, il=None), f) == []
    assert filtre_disi_nedenleri(ilan(il="Ankara"), f) == ["il"]


def test_marka_model_filtresi():
    f = AramaFiltreleri(modeller=["fiat/egea"])
    assert filtre_disi_nedenleri(ilan(), f) == []
    assert filtre_disi_nedenleri(ilan(model="Linea"), f) == ["model"]


def test_marka_filtresi():
    f = AramaFiltreleri(markalar=["renault", "fiat"])
    assert filtre_disi_nedenleri(ilan(), f) == []
    assert filtre_disi_nedenleri(ilan(marka="Opel"), f) == ["marka"]


def test_bos_filtre_herseyi_kabul_eder():
    assert filtre_disi_nedenleri(ilan(yil=1990, km=900000), AramaFiltreleri()) == []
