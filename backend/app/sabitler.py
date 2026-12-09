"""Arama formundaki sabit seçenek listeleri."""

from app.normalize import anahtar

YAKITLAR = [
    {"anahtar": "benzin", "ad": "Benzin"},
    {"anahtar": "benzin_lpg", "ad": "Benzin + LPG"},
    {"anahtar": "dizel", "ad": "Dizel"},
    {"anahtar": "hibrit", "ad": "Hibrit"},
    {"anahtar": "elektrik", "ad": "Elektrik"},
]
VITESLER = [
    {"anahtar": "duz", "ad": "Düz"},
    {"anahtar": "otomatik", "ad": "Otomatik"},
    {"anahtar": "yari_otomatik", "ad": "Yarı otomatik"},
]
SATICI_TIPLERI = [
    {"anahtar": "sahibinden", "ad": "Sahibinden"},
    {"anahtar": "galeri", "ad": "Galeriden"},
    {"anahtar": "yetkili_bayi", "ad": "Yetkili bayiden"},
]
# arabam.com'daki adlarıyla (adres parametresine olduğu gibi gider)
KASALAR = ["Cabrio", "Coupe", "Hatchback/3", "Hatchback/5", "MPV", "Panelvan", "Pick-up",
           "Roadster", "Sedan", "Station wagon", "SUV"]
RENKLER = ["Altın", "Bej", "Beyaz", "Bordo", "Füme", "Gri", "Gümüş Gri", "Kahverengi", "Kırmızı",
           "Lacivert", "Mavi", "Mor", "Pembe", "Sarı", "Siyah", "Turkuaz", "Turuncu", "Yeşil"]

_ILLER = """Adana Adıyaman Afyonkarahisar Ağrı Amasya Ankara Antalya Artvin Aydın Balıkesir Bilecik
Bingöl Bitlis Bolu Burdur Bursa Çanakkale Çankırı Çorum Denizli Diyarbakır Edirne Elazığ Erzincan
Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Isparta Mersin İstanbul İzmir Kars
Kastamonu Kayseri Kırklareli Kırşehir Kocaeli Konya Kütahya Malatya Manisa Kahramanmaraş Mardin
Muğla Muş Nevşehir Niğde Ordu Rize Sakarya Samsun Siirt Sinop Sivas Tekirdağ Tokat Trabzon Tunceli
Şanlıurfa Uşak Van Yozgat Zonguldak Aksaray Bayburt Karaman Kırıkkale Batman Şırnak Bartın Ardahan
Iğdır Yalova Karabük Kilis Osmaniye Düzce"""
_ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"
ILLER = sorted(
    ({"ad": ad, "anahtar": anahtar(ad)} for ad in _ILLER.split()),
    key=lambda il: [_ALFABE.find(h) for h in il["ad"].replace("I", "ı").replace("İ", "i").lower()],
)

# Marka listesi henüz dolmamışken (ilk arabam.com kaydından önce) serbest aramanın tanıyacağı yaygın markalar
YAYGIN_MARKALAR = ["Alfa Romeo", "Audi", "BMW", "BYD", "Chery", "Chevrolet", "Citroen", "Cupra", "Dacia", "DS",
                   "Fiat", "Ford", "Honda", "Hyundai", "Jeep", "Kia", "Land Rover", "Lexus", "Mazda",
                   "Mercedes-Benz", "MG", "Mini", "Mitsubishi", "Nissan", "Opel", "Peugeot", "Porsche", "Renault",
                   "Seat", "Skoda", "Subaru", "Suzuki", "Tesla", "Tofaş", "Togg", "Toyota", "Volkswagen", "Volvo"]
