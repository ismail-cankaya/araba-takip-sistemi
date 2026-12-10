import { describe, expect, it } from "vitest";
import { ornekHasar } from "@/test/hasar";
import { hasarOzetMetni, hasarTercihineEkle, tramerMetni } from "./hasar";

const metinler = (o: ReturnType<typeof hasarOzetMetni>) => o.parcalar.map((p) => p.metin);

describe("hasarOzetMetni", () => {
  it("bilgi yoksa gri", () => {
    expect(hasarOzetMetni(null, [])).toEqual({ ton: "yok", parcalar: [{ metin: "Hasar bilgisi yok", kirmizi: false }] });
  });

  it("hiçbir şey belirtilmemişse", () => {
    const o = hasarOzetMetni(ornekHasar(), []);
    expect(o.ton).toBe("yok");
    expect(metinler(o)).toEqual(["Boya/değişen belirtilmemiş"]);
  });

  it("temiz", () => {
    const o = hasarOzetMetni(ornekHasar({ boyasiz: true, degisensiz: true, tramer: 0 }), []);
    expect(o).toEqual({ ton: "temiz", parcalar: [{ metin: "Boyasız, değişensiz", kirmizi: false }] });
  });

  it("sayılar, tramer ve ihlal eden parça başta kırmızı", () => {
    const h = ornekHasar({ parcalar: { kaput: "degisen", sag_on_kapi: "degisen", tavan: "boyali", bagaj: "lokal" }, tramer: 8000 });
    const o = hasarOzetMetni(h, ["kaput"]);
    expect(o.ton).toBe("var");
    expect(o.parcalar).toEqual([
      { metin: "Kaput değişen", kirmizi: true },
      { metin: "2 değişen", kirmizi: false },
      { metin: "1 boyalı", kirmizi: false },
      { metin: "1 lokal", kirmizi: false },
      { metin: "8 bin TL tramer", kirmizi: false },
    ]);
  });

  it("sayı ve tramer ihlalleri kırmızı, ağır hasar en başta", () => {
    const h = ornekHasar({ parcalar: { tavan: "boyali" }, tramer: 30000, agir_hasar: true, degisensiz: true });
    const o = hasarOzetMetni(h, ["boyali_sayisi", "tramer", "agir_hasar"]);
    expect(o.parcalar).toEqual([
      { metin: "Ağır hasar", kirmizi: true },
      { metin: "değişensiz", kirmizi: false },
      { metin: "1 boyalı", kirmizi: true },
      { metin: "30 bin TL tramer", kirmizi: true },
    ]);
  });

  it("tramer biçimi", () => {
    expect(tramerMetni(750)).toBe("750 TL");
    expect(tramerMetni(12500)).toBe("12,5 bin TL");
    expect(tramerMetni(1250000)).toBe("1,25 milyon TL");
  });

  it("eşlenemeyen hasar ve çelişki satırda görünür, temiz denmez", () => {
    const o = hasarOzetMetni(ornekHasar({ diger: ["sağ çamurluk (değişen)"] }), []);
    expect(o.ton).toBe("var");
    expect(o.parcalar).toEqual([{ metin: "1 diğer", kirmizi: false }]);
    const c = hasarOzetMetni(ornekHasar({ boyasiz: true, degisensiz: true, cakismalar: ["Sitede boyalı: Tavan; açıklamada geçmiyor"] }), []);
    expect(c.ton).toBe("var");
    expect(c.parcalar).toEqual([
      { metin: "değişensiz", kirmizi: false },
      { metin: "boyasız", kirmizi: false },
      { metin: "site ≠ açıklama", kirmizi: false, uyari: true },
    ]);
  });
});

describe("hasarTercihineEkle", () => {
  it("öneriyi mevcut tercihin üstüne yazar, parçaları birleştirir, ağır hasarı kapatmaz", () => {
    const mevcut = { parcalar: { tavan: "boya" as const }, en_cok_degisen: 1, en_cok_boyali: 2, tramer_ust: null,
                     agir_hasar: true, eylem: "gizle" as const };
    expect(hasarTercihineEkle(mevcut, { parcalar: { kaput: "degisen" }, en_cok_boyali: 0, agir_hasar: false })).toEqual({
      ...mevcut, parcalar: { tavan: "boya", kaput: "degisen" }, en_cok_boyali: 0,
    });
  });
});
