"""Ana sayfa fırsat kartları için kısa risk rozetleri.

Risk profili varsa (`Ilan.risk`) hasar rozetleri profilin hasar özetinden, diğerleri (ağır hasar, kullanım,
airbag/motor/şanzıman, belge, çelişki) `risk.rozetler`den gelir. Profil yoksa birleşik hasar (`Ilan.hasar`) ve
açıklamanın alıntılı bulguları (`IlanDetayi.bulgular`) kullanılır.
"""

from app.hasar import PARCALAR

KULLANIM_ADLARI = {"taksi": "Taksi çıkması", "ticari": "Ticari kullanılmış", "kiralik": "Kiralık çıkması"}


def hasar_biliniyor(h: dict | None) -> bool:
    """Parça durumu biliniyor mu: en az bir parça bildirilmiş ya da araç boyasız/değişensiz olarak biliniyor."""
    if not h:
        return False
    return bool(h.get("parcalar")) or bool(h.get("boyasiz")) or bool(h.get("degisensiz"))


def _tl(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " ₺"


def rozetler(h: dict | None, bulgular: list | None) -> list[dict]:
    """[{tur, metin, ton (iyi|dikkat|kotu|notr), aciklama}] — kötüden iyiye sıralı."""
    sonuc: list[dict] = []
    h = h or {}
    if h.get("agir_hasar"):
        sonuc.append({"tur": "agir_hasar", "metin": "Ağır hasar kaydı", "ton": "kotu", "aciklama": None})
    for b in bulgular or []:
        if b.get("tur") == "kullanim" and b.get("deger") in KULLANIM_ADLARI:
            if not any(r["tur"] == "kullanim" for r in sonuc):
                sonuc.append({"tur": "kullanim", "metin": KULLANIM_ADLARI[b["deger"]], "ton": "kotu",
                              "aciklama": b.get("alinti")})
    parcalar = h.get("parcalar") or {}
    degisen = sum(1 for p in PARCALAR if parcalar.get(p) == "degisen")
    boyali = sum(1 for p in PARCALAR if parcalar.get(p) in ("boyali", "lokal"))
    if degisen:
        sonuc.append({"tur": "degisen", "metin": f"{degisen} değişen", "ton": "dikkat", "aciklama": None})
    if boyali:
        sonuc.append({"tur": "boyali", "metin": f"{boyali} boyalı", "ton": "dikkat", "aciklama": None})
    if not degisen and not boyali and h.get("boyasiz") and h.get("degisensiz"):
        sonuc.append({"tur": "hasarsiz", "metin": "Boyasız, değişensiz", "ton": "iyi", "aciklama": None})
    tramer = h.get("tramer")
    if tramer:
        sonuc.append({"tur": "tramer", "metin": f"Tramer {_tl(int(tramer))}", "ton": "dikkat", "aciklama": None})
    elif tramer == 0:
        sonuc.append({"tur": "tramer", "metin": "Tramersiz", "ton": "iyi", "aciklama": None})
    cakismalar = h.get("cakismalar") or []
    if cakismalar:
        sonuc.append({"tur": "celiski", "metin": "Bilgiler çelişiyor", "ton": "dikkat",
                      "aciklama": "; ".join(cakismalar[:3])})
    return sonuc


HASAR_TURLERI = ("degisen", "boyali", "hasarsiz", "tramer")


def ilan_rozetleri(ilan, bulgular: list | None) -> list[dict]:
    """İlanın kart rozetleri: önce kötüler (ağır hasar, kullanım, işlemler), sonra hasar özeti, sonra belge/çelişki."""
    from app import risk
    if not ilan.risk:
        return rozetler(ilan.hasar, bulgular)
    hasar_r = [r for r in rozetler(risk.etkin_hasar(ilan), None) if r["tur"] in HASAR_TURLERI]
    riskli = risk.rozetler(ilan.risk)
    return [r for r in riskli if r["ton"] == "kotu"] + hasar_r + [r for r in riskli if r["ton"] != "kotu"]
