"""Gerçek tarayıcı: Xvfb sanal ekranında normal (headful) Debian Chromium, site başına kalıcı profil.
Gizleme yok: ek argüman, init script, parmak izi değişikliği yapılmaz."""

import logging
from pathlib import Path

from app.tarama.isci import SayfaBilgisi

log = logging.getLogger(__name__)
CHROMIUM = "/usr/bin/chromium"
YUKLEME_BEKLEME_MS = 3000
GIRIS_BEKLEME_MS = 5000


class PlaywrightTarayici:
    def __init__(self, profil_koku: str, okuyucular_js: str):
        from playwright.sync_api import sync_playwright

        self.profil_koku = Path(profil_koku)
        self.okuyucular_js = okuyucular_js
        self.pw = sync_playwright().start()
        self.baglam = None
        self.sayfa = None

    def ac(self, site: str) -> None:
        dizin = self.profil_koku / site
        dizin.mkdir(parents=True, exist_ok=True)
        for kilit in ("SingletonLock", "SingletonSocket", "SingletonCookie"):  # çöken önceki oturumdan kalanlar
            (dizin / kilit).unlink(missing_ok=True)
        self.baglam = self.pw.chromium.launch_persistent_context(
            str(dizin), headless=False, executable_path=CHROMIUM, locale="tr-TR", timezone_id="Europe/Istanbul",
            viewport={"width": 1366, "height": 900})
        self.sayfa = self.baglam.pages[0] if self.baglam.pages else self.baglam.new_page()

    def kapat(self) -> None:
        if self.baglam is not None:
            self.baglam.close()
        self.baglam = self.sayfa = None

    def durdur(self) -> None:
        self.kapat()
        self.pw.stop()

    def _bilgi(self) -> SayfaBilgisi:
        p = self.sayfa
        metin = p.evaluate("() => (document.body && document.body.innerText || '').slice(0, 1000)")
        return SayfaBilgisi(url=p.url, baslik=p.title(), metin_basi=metin, html=p.content())

    def git(self, url: str) -> SayfaBilgisi:
        self.sayfa.goto(url, wait_until="domcontentloaded", timeout=45000)
        self.sayfa.wait_for_timeout(YUKLEME_BEKLEME_MS)
        return self._bilgi()

    def oku(self, js_fonksiyon_adi: str) -> dict:
        return self.sayfa.evaluate(f"() => {{\n{self.okuyucular_js}\nreturn {js_fonksiyon_adi}();\n}}")

    def yenile(self) -> SayfaBilgisi:
        self.sayfa.wait_for_load_state("domcontentloaded")
        return self._bilgi()

    def giris_doldur(self, eposta: str, sifre: str) -> SayfaBilgisi:
        p = self.sayfa
        try:
            p.locator("input[type=email], input[name=username], #username").first.fill(eposta, timeout=15000)
            p.locator("input[type=password]").first.fill(sifre, timeout=15000)
            kutu = p.get_by_text("Oturum açık kalsın")
            if kutu.count():
                kutu.first.click()
            p.get_by_role("button", name="E-posta ile giriş yap").click(timeout=15000)
        except Exception:
            # Asıl hata metni girilen değerleri içerebilir: yerine sade bir hata (zincirsiz).
            raise RuntimeError("Giriş formu doldurulamadı (sayfa yapısı farklı olabilir)") from None
        try:
            p.wait_for_load_state("domcontentloaded", timeout=30000)
        except Exception:  # aynı sayfada hata mesajı gösterilmiş olabilir
            log.info("giriş sonrası sayfa yüklemesi beklenemedi")
        p.wait_for_timeout(GIRIS_BEKLEME_MS)
        return self._bilgi()
