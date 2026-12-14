import { describe, expect, it } from "vitest";
import { aciklamaBulgulari, buyukFoto, bulgulariCikar } from "./bulgular";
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

describe("alıntılı açıklama bulguları", () => {
  it("alıntılı bulgu aynı konudaki alan satırının yerini alır, kapsanmayan konular kalır", () => {
    const b = aciklamaBulgulari({ ...bos, tramer_tutari: 45000, hasar_kaydi: true, takas: true }, [
      { tur: "tramer", deger: 45000, alinti: "HASAR KAYDI 45000 TL VARDIR", yontem: "kural", guven: "yuksek", ton: "dikkat" },
      { tur: "kullanim", deger: "taksi", alinti: "taksi olarak kullanıldı", yontem: "kural", guven: "yuksek", ton: "dikkat" },
    ]);
    expect(b.filter((x) => x.baslik.startsWith("Tramer"))).toEqual([
      { ton: "dikkat", baslik: "Tramer 45.000 ₺", alinti: "HASAR KAYDI 45000 TL VARDIR", yontem: "kural" }]);
    expect(b.map((x) => x.baslik)).toEqual(expect.arrayContaining([
      "Taksi olarak kullanılmış", "Takas olur", "Boya durumu belirtilmemiş"]));
  });

  it("parça bulgusu boya ya da değişen konusunu kapsar; bilinmeyen tür atlanır", () => {
    const b = aciklamaBulgulari({ ...bos }, [
      { tur: "parca", deger: { parca: "tavan", durum: "degisen" }, alinti: "tavanı değişmiş", yontem: "model", guven: "orta", ton: "dikkat" },
      { tur: "yeni_tur", deger: 1, alinti: "x", yontem: "kural", guven: "yuksek", ton: "bilgi" },
    ]);
    expect(b[0]).toEqual({ ton: "dikkat", baslik: "Değişen: tavan", alinti: "tavanı değişmiş", yontem: "model" });
    expect(b.map((x) => x.baslik)).not.toContain("Değişen parça belirtilmemiş");
    expect(b.map((x) => x.baslik)).toContain("Boya durumu belirtilmemiş");
  });
});
