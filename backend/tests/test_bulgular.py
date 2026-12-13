import pytest

from app import bulgular


def _bul(metin, **kw):
    return bulgular.cikar(metin, **kw)


def _tur(liste, tur):
    return [b for b in liste if b["tur"] == tur]


def test_alinti_metinde_birebir_ve_120_karakteri_asmaz():
    metin = ("Aracımız çok temiz kullanılmıştır, bakımları yetkili serviste yapılmıştır ve tüm masrafları yapılmıştır. "
             "HASAR KAYDI YENİ KAYITLI 45000 BİN TL VARDIR. Lastikler yeni ayarında, iç döşemeler temiz.")
    b = _tur(_bul(metin), "tramer")[0]
    assert b["deger"] == 45000 and b["yontem"] == "kural" and b["guven"] == "yuksek" and b["ton"] == "dikkat"
    assert b["alinti"] == "HASAR KAYDI YENİ KAYITLI 45000 BİN TL VARDIR"
    uzun = "kelime " * 60 + "tramer 12.500 TL " + "kelime " * 60
    a = _tur(_bul(uzun), "tramer")[0]["alinti"]
    assert len(a) <= 120 and "tramer 12.500 TL" in a


def test_alintida_ad_temizlenir():
    b = _tur(_bul("Ahmet Bey'in aracıdır, tramer 3.000 TL"), "tramer")[0]
    assert "Ahmet" not in b["alinti"] and "[ad]" in b["alinti"]


@pytest.mark.parametrize("metin, beklenen", [
    ("Sol ön kapı ve sağ arka çamurluk değişen, kaput lokal boyalı.",
     {("sol ön kapı", "degisen"), ("sağ arka çamurluk", "degisen"), ("kaput", "lokal_boyali")}),
    ("aracın üzerine beton düşmesi sonucu tavanı değişmiş ve muhtelif yerlerinde boya var.", {("tavanı", "degisen")}),
    ("Değişen parçalar: sağ ön çamurluk, bagaj kapağı. Başka işlem yok.",
     {("sağ ön çamurluk", "degisen"), ("bagaj kapağı", "degisen")}),
    ("BASKI BALATASI YENİ DEĞİŞTİ, motor yağı değişti, akü değişti", set()),
    ("Aracımızda değişen yok, boyalı parça yoktur", set()),
])
def test_parca_bulgulari(metin, beklenen):
    b = _tur(_bul(metin), "parca")
    assert {(x["deger"]["parca"], x["deger"]["durum"]) for x in b} == beklenen
    assert all(x["alinti"] in metin for x in b)


@pytest.mark.parametrize("metin, deger, ton", [
    ("2019a kadar taksi olarak kullanıldı sonra hususiye çevrildi.", "taksi", "dikkat"),
    ("Taksiden çıkma araç, motoru yenilendi.", "taksi", "dikkat"),
    ("Araç taksi çıkması değildir, ilk sahibinden.", "hususi", "iyi"),
    ("Ticari plakalı olarak kullanıldı.", "ticari", "dikkat"),
    ("Rent a car firmasından çıkma, filo aracı.", "kiralik", "dikkat"),
    ("Kiralıktan çıkma değildir.", "hususi", "iyi"),
])
def test_kullanim_kurallari(metin, deger, ton):
    b = _tur(_bul(metin), "kullanim")
    assert [(x["deger"], x["ton"]) for x in b] == [(deger, ton)]


def test_bayi_reklami_ticari_sayilmaz_ve_modele_sorulmaz():
    sorulan = []
    metin = "TİCARİ ARAÇLARIMIZA (doblo,caddy) % 80 48 AY KREDİ İMKANI SUNUYORUZ."
    assert _tur(_bul(metin, model_sor=lambda c: sorulan.append(c) or "ticari"), "kullanim") == []
    assert sorulan == []


def test_belirsiz_kullanim_cumlesi_modele_sorulur_ve_alinti_dogrulanir():
    sorulan = []
    metin = "Bakımlı araç. Önceden bir şirkette ticari amaçla da kullanılmış olabilir. Temiz."
    b = _tur(_bul(metin, model_sor=lambda c: sorulan.append(c) or "ticari"), "kullanim")
    assert len(sorulan) == 1 and "ticari amaçla" in sorulan[0]
    assert [(x["deger"], x["yontem"], x["guven"]) for x in b] == [("ticari", "model", "orta")]
    assert b[0]["alinti"] in metin
    assert _tur(_bul(metin, model_sor=lambda c: "ilgisiz"), "kullanim") == []


def test_model_hatasi_bulgulari_bozmaz():
    def bozuk(_):
        raise RuntimeError("ollama kapalı")
    metin = "Önceden ticari amaçla kullanılmış olabilir. Tramer 5.000 TL."
    b = _bul(metin, model_sor=bozuk)
    assert _tur(b, "kullanim") == [] and _tur(b, "tramer")[0]["deger"] == 5000


@pytest.mark.parametrize("metin, tur, deger, ton", [
    ("2 airbag açtı, yenilendi.", "airbag", "acmis", "dikkat"),
    ("Airbagler orijinal, açmamış.", "airbag", "orijinal", "iyi"),
    ("Şanzıman revizyonlu.", "sanzuman", "islem", "dikkat"),
    ("Motor rektifiye yapıldı.", "motor", "islem", "dikkat"),
    ("MOTOR YÜRÜYEN AKSAMI MASRAFSIZ", "motor", "sorunsuz", "iyi"),
    ("Kilometresi oynanmış olabilir, bilginize.", "km", "supheli", "dikkat"),
    ("KİLOMETRESİ ORİJİNALDİR", "km", "orijinal", "iyi"),
    ("EKSPERTİZ RAPORU FOTOĞRAF LAR ARASINDA VARDIR", "ekspertiz", "fotograflarda", "bilgi"),
    ("Ağır hasar kayıtlıdır.", "agir_hasar", True, "dikkat"),
    ("Ağır hasar kaydı yoktur.", "agir_hasar", False, "iyi"),
    ("HASAR KAYDI YOK.", "hasar_kaydi", False, "iyi"),
])
def test_diger_bulgular(metin, tur, deger, ton):
    b = _tur(_bul(metin), tur)
    assert [(x["deger"], x["ton"]) for x in b] == [(deger, ton)]
    assert b[0]["alinti"] in metin


def test_motor_bakimi_islem_sayilmaz_ve_motor_sanzuman_birlikte():
    b = _bul("Motor yağı ve filtreleri değişti. ARACIMIZIN MOTORU ŞANZIMANI SORUNSUZDUR")
    assert [(x["tur"], x["deger"]) for x in b if x["tur"] in ("motor", "sanzuman")] == [
        ("motor", "sorunsuz"), ("sanzuman", "sorunsuz")]


def test_genel_beyan_kuralla_tutarli():
    b = _tur(_bul("Aracım hatasız boyasız, tramer kaydı yoktur."), "genel_beyan")
    assert [x["deger"] for x in b] == ["hatasiz"]
    assert _tur(_bul("ŞASE PODYE HATASIZ"), "genel_beyan") == []


def test_model_parcasi_alintiyla_dogrulanir():
    metin = "BOYA 4 PARÇA SAĞ ARKA KAPI ÇAMURLUK SOL ARKA KAPI ÇAMURLUK. Tavan orijinal."
    alanlar = {"boyali_parcalar": ["sağ arka kapı", "tavan"], "degisen_parcalar": None, "lokal_boyali_parcalar": None}
    b = _tur(_bul(metin, alanlar=alanlar), "parca")
    assert [(x["deger"]["parca"], x["yontem"]) for x in b] == [("sağ arka kapı", "model")]
    assert bulgular.parca_alintisi(metin, "tavan", "boyali") is None


def test_ayni_bulgu_bir_kez():
    b = _bul("Tramer 5.000 TL. Tekrar: tramer 5.000 TL.")
    assert len(_tur(b, "tramer")) == 1


@pytest.mark.parametrize("metin, durum, adet", [
    ("ARAÇ TEMİZ BAKIMLI, 2 PARÇA BOYALI, TRAMER KAYDI 4.500 TL.", "boyali", 2),
    ("BOYA 4 PARÇA SAĞ ARKA KAPI ÇAMURLUK", "boyali", 4),
    ("üç parça lokal boyalı", "lokal_boyali", 3),
    ("Değişen: 1 parça", "degisen", 1),
])
def test_parca_sayisi(metin, durum, adet):
    b = _tur(_bul(metin), "parca_sayisi")
    assert [x["deger"] for x in b] == [{"durum": durum, "adet": adet}]


def test_model_parcasi_baska_bolumdeki_durumla_dogrulanmaz():
    metin = "Sol ön kapı ve sağ arka çamurluk değişen, kaput lokal boyalı."
    alanlar = {"boyali_parcalar": ["sol ön kapı", "sağ arka çamurluk"], "lokal_boyali_parcalar": ["kaput"],
               "degisen_parcalar": ["sol ön kapı"]}
    b = _tur(_bul(metin, alanlar=alanlar), "parca")
    assert {(x["deger"]["parca"], x["deger"]["durum"], x["yontem"]) for x in b} == {
        ("sol ön kapı", "degisen", "kural"), ("sağ arka çamurluk", "degisen", "kural"),
        ("kaput", "lokal_boyali", "kural")}


def test_model_kullanim_cevabi_cumledeki_sozcukle_dogrulanir():
    metin = "Önceden bir şirkette ticari amaçla da kullanılmış olabilir."
    assert _tur(_bul(metin, model_sor=lambda c: "taksi"), "kullanim") == []


def test_virgulu_asan_mekanik_beyan_yok():
    b = _bul("Şanzıman revizyonlu, motor yürüyen sorunsuz")
    assert [(x["tur"], x["deger"]) for x in b] == [("sanzuman", "islem"), ("motor", "sorunsuz")]
