import { describe, expect, it } from "vitest";
import { bant } from "./bant";
import type { YilBandi } from "./types";

const b: YilBandi = { yil: 2010, adet: 5, en_dusuk: 100, dusuk_ust: 200, ortanca: 300, yuksek_alt: 400, en_yuksek: 500, az_veri: false };

describe("fiyat bandı", () => {
  it("sınırlar dahil", () => {
    expect(bant(100, b)).toBe("dusuk");
    expect(bant(200, b)).toBe("dusuk");
    expect(bant(201, b)).toBe("orta");
    expect(bant(399, b)).toBe("orta");
    expect(bant(400, b)).toBe("yuksek");
  });

  it("çeyrek yoksa hepsi orta", () => {
    expect(bant(100, { ...b, dusuk_ust: null, yuksek_alt: null })).toBe("orta");
  });
});
