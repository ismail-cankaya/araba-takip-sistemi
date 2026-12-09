import { describe, expect, it } from "vitest";
import { buyukFoto, bulgulariCikar } from "./bulgular";
import type { AciklamaAlanlari } from "./types";

const bos: AciklamaAlanlari = {
  hasar_kaydi: null, tramer_tutari: null, agir_hasar: null, boyali_parcalar: null, lokal_boyali_parcalar: null,
  degisen_parcalar: null, ekspertiz_var: null, takas: null, acil: null, pazarlik: null, sinyaller: [],
};

describe("açıklama bulguları", () => {
  it("boyalı parçalar dikkat", () => {
    const b = bulgulariCikar({ ...bos, boyali_parcalar: ["kaput", "tavan"] });
    expect(b).toContainEqual({ ton: "dikkat", baslik: "2 parça boyalı", ayrinti: "kaput, tavan" });
  });

  it("değişen yok iyi", () => {
    expect(bulgulariCikar({ ...bos, degisen_parcalar: [] })).toContainEqual({ ton: "iyi", baslik: "Değişen parça yok" });
  });

  it("tramer tutarı dikkat", () => {
    expect(bulgulariCikar({ ...bos, hasar_kaydi: true, tramer_tutari: 12500 }))
      .toContainEqual({ ton: "dikkat", baslik: "Tramer 12.500 ₺" });
  });

  it("takas, acil, pazarlık bilgi; bilinmeyen alan belirtilmemiş", () => {
    const b = bulgulariCikar({ ...bos, takas: true, acil: true, pazarlik: true });
    expect(b.filter((x) => x.ton === "bilgi").map((x) => x.baslik)).toEqual(
      expect.arrayContaining(["Takas olur", "Acil satılık", "Pazarlık payı var", "Değişen parça belirtilmemiş"]));
  });

  it("dikkat önce, iyi sonra", () => {
    const b = bulgulariCikar({ ...bos, degisen_parcalar: [], agir_hasar: true });
    expect(b[0].ton).toBe("dikkat");
  });
});

describe("büyük fotoğraf", () => {
  it("240x180 → 800x600", () => {
    expect(buyukFoto("https://arbstorage.mncdn.com/ilanfotograflari/2026/12/09/x_240x180.jpg"))
      .toBe("https://arbstorage.mncdn.com/ilanfotograflari/2026/12/09/x_800x600.jpg");
    expect(buyukFoto(null)).toBeNull();
    expect(buyukFoto("https://x/y.jpg")).toBe("https://x/y.jpg");
  });
});
