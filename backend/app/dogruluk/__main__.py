"""Kullanım:
  uv run python -m app.dogruluk sec [--adet 40] [--dosya yol]   # ön etiketli seti yazar (var olanı ezmez)
  uv run python -m app.dogruluk olc [--dosya yol]               # onaylı etiketlerle ölçer
"""

import argparse
import json
from pathlib import Path

from app.db import SessionLocal
from app.dogruluk import VARSAYILAN_DOSYA, dosyaya_yaz, olc, sec


def main() -> None:
    a = argparse.ArgumentParser(prog="python -m app.dogruluk")
    a.add_argument("komut", choices=["sec", "olc"])
    a.add_argument("--adet", type=int, default=40)
    a.add_argument("--dosya", type=Path, default=VARSAYILAN_DOSYA)
    a.add_argument("--ez", action="store_true", help="sec: var olan etiket dosyasının üzerine yaz")
    g = a.parse_args()
    with SessionLocal() as s:
        if g.komut == "sec":
            if g.dosya.exists() and not g.ez:
                raise SystemExit(f"{g.dosya} zaten var; onaylanmış etiketler kaybolmasın diye ezilmedi (--ez).")
            veri = sec(s, g.adet)
            dosyaya_yaz(veri, g.dosya)
            print(f"{len(veri['etiketler'])} ilan yazıldı ({veri['belgeli']} belgeli): {g.dosya}")
            if veri["eksik_belgeli"]:
                print(f"Uyarı: belgeli ilan {veri['eksik_belgeli']} eksik; önce fotoğraf analizi çalışmalı.")
        else:
            veri = json.loads(g.dosya.read_text(encoding="utf-8"))
            print(json.dumps(olc(s, veri["etiketler"]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
