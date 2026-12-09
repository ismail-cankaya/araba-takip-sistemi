"""Satıcıya sorulacaklar: kural tabanlı liste + isteğe bağlı bulut modeli."""
import hashlib
import json
from datetime import datetime

from app.arac import Gecmis
from app.models import Degerleme, Ilan


def _binlik(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def kural_sorulari(ilan: Ilan, detay: dict | None, d: Degerleme | None, simdi: datetime,
                   gecmis: Gecmis | None = None) -> list[str]:
    a = detay or {}
    s: list[str] = []
    if a.get("hasar_kaydi") is None and a.get("tramer_tutari") is None:
        s.append("Tramer kaydı var mı, varsa tutarı ve hangi parçalar için?")
    elif a.get("tramer_tutari"):
        s.append(f"{_binlik(a['tramer_tutari'])} TL'lik tramer kaydı hangi kazadan, hangi parçalar onarıldı?")
    elif a.get("hasar_kaydi"):
        s.append("Hasar kaydının tutarı ve onarılan parçalar neler?")
    parcalar = [*(a.get("degisen_parcalar") or []), *(a.get("boyali_parcalar") or []),
                *(a.get("lokal_boyali_parcalar") or [])]
    if parcalar:
        s.append(f"Değişen/boyalı parçalar ({', '.join(parcalar)}) orijinal mi, nerede yapıldı?")
    elif a.get("boyali_parcalar") is None or a.get("degisen_parcalar") is None:
        s.append("Boyalı veya değişen parça var mı?")
    if not a.get("ekspertiz_var"):
        s.append("Seçeceğim bir yerde ekspertiz yaptırmama izin verir misiniz?")
    if ilan.yakit == "benzin_lpg":
        s.append("LPG ruhsata işli mi? Sistemin markası, takılma yılı ve tüpün son kullanma/muayene tarihi nedir?")
    if ilan.km and ilan.km >= 120000:
        s.append("Triger seti (veya zincir), debriyaj ve amortisörler en son kaçıncı km'de değişti?")
    if ilan.vites in ("otomatik", "yari_otomatik") and ilan.km and ilan.km >= 100000:
        s.append("Şanzıman yağı ve bakımı yapıldı mı, vites geçişlerinde vuruntu var mı?")
    s.append("Periyodik bakımlar nerede yapıldı, faturaları/servis kayıtları var mı?")
    if ilan.satici_tipi == "galeri":
        s.append("Araç galeriye ne zaman, kimden geldi? Fatura ve garanti veriliyor mu?")
    else:
        s.append("Araç sizin adınıza mı kayıtlı, kaçıncı sahibisiniz?")
    fiyatlar = gecmis.fiyat_listesi() if gecmis else [f.fiyat for f in ilan.fiyatlar]
    dusus = sum(1 for x, y in zip(fiyatlar, fiyatlar[1:]) if y < x)
    gun = (simdi - (gecmis or ilan).ilk_gorulme).days
    if dusus:
        s.append(f"Fiyat {dusus} kez düşürülmüş ({_binlik(fiyatlar[0])} → {_binlik(ilan.son_fiyat)} TL); "
                 "son fiyatta pazarlık payı var mı?")
    if gun >= 30:
        s.append(f"İlan en az {gun} gündür yayında; satılmamasının bir nedeni var mı?")
    if d is not None and d.sapma_yuzde <= -15:
        s.append(f"Fiyat piyasanın %{abs(d.sapma_yuzde):.0f} altında; neden bu kadar uygun?")
    return s


def ai_girdisi(ilan: Ilan, detay: dict | None, d: Degerleme | None, simdi: datetime,
               gecmis: Gecmis | None = None) -> dict:
    return {
        "arac": {k: getattr(ilan, k) for k in
                 ("marka", "model", "seri", "yil", "km", "yakit", "vites", "kasa", "renk", "il", "satici_tipi")},
        "fiyat_tl": ilan.son_fiyat,
        "fiyat_gecmisi_tl": gecmis.fiyat_listesi() if gecmis else [f.fiyat for f in ilan.fiyatlar],
        "yayinda_gun_en_az": (simdi - (gecmis or ilan).ilk_gorulme).days,
        "piyasa": {"adil_deger_tl": d.adil_deger, "sapma_yuzde": d.sapma_yuzde} if d else None,
        "aciklamadan_cikarilanlar": detay,
    }


def girdi_ozeti(girdi: dict) -> str:
    """Önbellek anahtarı; yalnızca gün geçmesiyle değişen alan dışarıda tutulur."""
    girdi = {k: v for k, v in girdi.items() if k != "yayinda_gun_en_az"}
    return hashlib.sha256(json.dumps(girdi, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


AI_SISTEM = (
    "İkinci el araç almak isteyen birine yardım ediyorsun. Verilen araç özelliklerine, fiyat geçmişine, piyasa "
    "karşılaştırmasına ve ilan açıklamasından çıkarılmış bilgilere bakarak satıcıya sorulması gereken, bu araca "
    "özgü en çok 8 soru yaz. Bu model ve motorun bilinen kronik sorunlarını, km ve yaşa göre beklenen bakımları ve "
    "verideki tutarsızlıkları hedefle. Genel geçer soruları (tramer var mı, ekspertiz yaptırabilir miyim, kaçıncı "
    "sahibi gibi) tekrar etme; bunlar zaten listede. Kısa, net, Türkçe sorular yaz."
)
AI_SEMA = {
    "type": "object",
    "properties": {"sorular": {"type": "array", "items": {"type": "string"}}},
    "required": ["sorular"],
    "additionalProperties": False,
}
