"""Risk analizi doğruluk ölçümü (Aşama 5).

Akış:
1. `sec`: doğrulama seti seçilir (varsayılan 40 ilan, en az 15'inde ekspertiz/tramer görseli). Profilden ön etiket
   üretilip JSON dosyasına yazılır (backend/data, git dışı).
2. İsmail her ilanı açıp ön etiketi düzeltir ve `"onaylandi": true` yapar. Bu adım otomatikleştirilemez.
3. `olc`: onaylı etiketlerle profilin güncel hâli karşılaştırılır. Parça doğruluğu, değişen ve tramer duyarlılığı,
   taksi/ticari/kiralık ve çelişki tespiti ölçülür.

Kabul eşikleri İsmail'le belirlenecek; burada yalnızca ölçülür, karar verilmez.
"""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.hasar import PARCALAR
from app.models import Ilan, IlanFotografi

VARSAYILAN_DOSYA = Path(__file__).resolve().parents[2] / "data" / "dogruluk_etiketleri.json"
KULLANIM_RISKLI = {"taksi", "ticari", "kiralik"}


def on_etiket(ilan: Ilan) -> dict:
    """Profilden düzeltilecek etiket: parça durumu (bilinmeyen null), tramer, ağır hasar, kullanım, çelişki var mı."""
    p = ilan.risk or {}
    return {
        "ilan_id": ilan.id, "url": ilan.url, "baslik": ilan.model_adi, "onaylandi": False,
        "parcalar": {k: (p.get("parcalar") or {}).get(k, {}).get("durum") for k in PARCALAR},
        "tramer": (p.get("tramer") or {}).get("tutar"),
        "agir_hasar": (p.get("agir_hasar") or {}).get("deger"),
        "kullanim": (p.get("kullanim") or {}).get("deger"),
        "celiski": bool(p.get("celiskiler")),
        "not": "",
    }


def sec(session: Session, adet: int = 40, belgeli_en_az: int = 15) -> dict:
    """Profili olan, detayı taranmış ilanlardan set: önce belge görseli okunanlar, sonra çelişkili ve riskli
    kullanımlılar, kalanı en yeni detaylılar. Belgeli ilan yetmezse `eksik` söyler."""
    belgeli_idler = set(session.scalars(select(IlanFotografi.ilan_id).where(
        IlanFotografi.durum == "tamam", IlanFotografi.sinif.in_(("ekspertiz_raporu", "tramer_ekrani")))))
    adaylar = list(session.scalars(select(Ilan).where(Ilan.risk.is_not(None), Ilan.detay_zamani.is_not(None))
                                   .order_by(Ilan.detay_zamani.desc(), Ilan.id.desc())))
    belgeli = [i for i in adaylar if i.id in belgeli_idler]
    ilginc = [i for i in adaylar if i.id not in belgeli_idler and (
        i.risk.get("celiskiler") or (i.risk.get("kullanim") or {}).get("deger") in KULLANIM_RISKLI)]
    secilen: list[Ilan] = []
    for grup in (belgeli, ilginc, adaylar):
        for i in grup:
            if len(secilen) < adet and i not in secilen:
                secilen.append(i)
    return {"etiketler": [on_etiket(i) for i in secilen], "belgeli": sum(i.id in belgeli_idler for i in secilen),
            "eksik_belgeli": max(0, belgeli_en_az - len(belgeli))}


def _oran(pay: int, payda: int) -> float | None:
    return round(pay / payda, 3) if payda else None


def olc(session: Session, etiketler: list[dict]) -> dict:
    """Onaylı etiketler ile profilin güncel hâli. Etikette null olan parça ölçüme girmez."""
    onayli = [e for e in etiketler if e.get("onaylandi")]
    parca_dogru = parca_toplam = degisen_bulunan = degisen_toplam = 0
    tramer_bulunan = tramer_toplam = 0
    kullanim = {"dogru_pozitif": 0, "yanlis_pozitif": 0, "kacan": 0}
    celiski = {"dogru_pozitif": 0, "yanlis_pozitif": 0, "kacan": 0}
    hatalar = []
    for e in onayli:
        ilan = session.get(Ilan, e["ilan_id"])
        tahmin = on_etiket(ilan) if ilan else None
        if tahmin is None:
            hatalar.append({"ilan_id": e["ilan_id"], "sorun": "ilan yok"})
            continue
        for p, gercek in (e.get("parcalar") or {}).items():
            if gercek is None:
                continue
            t = tahmin["parcalar"].get(p)
            parca_toplam += 1
            parca_dogru += t == gercek
            if gercek == "degisen":
                degisen_toplam += 1
                degisen_bulunan += t == "degisen"
            if t != gercek:
                hatalar.append({"ilan_id": e["ilan_id"], "konu": p, "gercek": gercek, "tahmin": t})
        if (e.get("tramer") or 0) > 0:
            tramer_toplam += 1
            tramer_bulunan += (tahmin["tramer"] or 0) > 0
        for ad, sayac, gercek, t in (
                ("kullanim", kullanim, e.get("kullanim") in KULLANIM_RISKLI, tahmin["kullanim"] in KULLANIM_RISKLI),
                ("celiski", celiski, bool(e.get("celiski")), tahmin["celiski"])):
            if gercek and t:
                sayac["dogru_pozitif"] += 1
            elif t:
                sayac["yanlis_pozitif"] += 1
            elif gercek:
                sayac["kacan"] += 1
            if gercek != t:
                hatalar.append({"ilan_id": e["ilan_id"], "konu": ad, "gercek": gercek, "tahmin": t})

    def ozet(s):
        return {**s, "duyarlilik": _oran(s["dogru_pozitif"], s["dogru_pozitif"] + s["kacan"]),
                "kesinlik": _oran(s["dogru_pozitif"], s["dogru_pozitif"] + s["yanlis_pozitif"])}

    return {
        "onayli": len(onayli), "toplam": len(etiketler),
        "parca_dogrulugu": _oran(parca_dogru, parca_toplam), "parca_sayisi": parca_toplam,
        "degisen_duyarliligi": _oran(degisen_bulunan, degisen_toplam), "degisen_sayisi": degisen_toplam,
        "tramer_duyarliligi": _oran(tramer_bulunan, tramer_toplam), "tramerli_sayisi": tramer_toplam,
        "kullanim": ozet(kullanim), "celiski": ozet(celiski), "hatalar": hatalar,
    }


def dosyaya_yaz(veri: dict, yol: Path = VARSAYILAN_DOSYA) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")


def belgeli_sayisi(session: Session) -> int:
    return session.scalar(select(func.count(func.distinct(IlanFotografi.ilan_id))).where(
        IlanFotografi.durum == "tamam", IlanFotografi.sinif.in_(("ekspertiz_raporu", "tramer_ekrani")))) or 0
