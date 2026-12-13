import { describe, expect, it } from "vitest";
import { aktifMi, ALT_MENU, DIGER_MENU, MENU } from "./menu";

describe("menü", () => {
  it("aktifMi", () => {
    expect(aktifMi("/", "/ilanlar")).toBe(false);
    expect(aktifMi("/", "/")).toBe(true);
    expect(aktifMi("/ilanlar", "/ilanlar/5")).toBe(true);
    expect(aktifMi("/ilanlar", "/ilanlar")).toBe(true);
    expect(aktifMi("/aramalar", "/aramalarx")).toBe(false);
    expect(aktifMi("/ilanlar", "/piyasa/renault/clio")).toBe(true);  // model piyasası İlanlar'ın parçası
  });

  it("gruplar ve sıra spec ile aynı", () => {
    expect(MENU.map((g) => g.grup)).toEqual(["Takip", "Toplama", "Araçlar", null]);
    expect(MENU.flatMap((g) => g.ogeler.map((o) => o.ad))).toEqual([
      "Ana sayfa", "İlanlar", "Aramalar", "Taramalar", "Kayıtlar",
      "Maliyet", "Aracımı satarsam", "Günlük özet", "Tercihler", "Ayarlar",
    ]);
    expect(MENU.flatMap((g) => g.ogeler).some((o) => o.yol === "/piyasa")).toBe(false);  // İlanlar'la birleşti
  });

  it("alt çubukta 4 öğe, gerisi Diğer'de", () => {
    expect(ALT_MENU.map((o) => o.yol)).toEqual(["/", "/ilanlar", "/aramalar", "/taramalar"]);
    expect(DIGER_MENU.map((o) => o.ad)).toEqual([
      "Kayıtlar", "Maliyet", "Aracımı satarsam", "Günlük özet", "Tercihler", "Ayarlar",
    ]);
  });
});
