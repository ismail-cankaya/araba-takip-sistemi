import { describe, expect, it } from "vitest";
import { goreceZaman, km, sayi, tarihSaat, tl } from "./bicim";

describe("biçimlendirme", () => {
  it("TL ve km", () => {
    expect(tl(458000)).toBe("458.000 ₺");
    expect(tl(null)).toBe("—");
    expect(km(201000)).toBe("201.000 km");
    expect(km(undefined)).toBe("—");
    expect(sayi(1234567)).toBe("1.234.567");
  });

  it("tarih", () => {
    expect(tarihSaat(null)).toBe("—");
    expect(tarihSaat("2026-12-10T06:00:00Z")).toContain("09:00");
  });

  it("göreceli zaman", () => {
    const simdi = new Date("2026-12-10T12:00:00Z");
    expect(goreceZaman("2026-12-10T11:57:00Z", simdi)).toBe("3 dk önce");
    expect(goreceZaman("2026-12-10T11:59:40Z", simdi)).toBe("az önce");
    expect(goreceZaman("2026-12-10T09:00:00Z", simdi)).toBe("3 saat önce");
    expect(goreceZaman("2026-12-09T19:41:00Z", simdi)).toBe("dün 22:41");
    expect(goreceZaman("2026-12-05T09:00:00Z", simdi)).toBe("5 gün önce");
  });
});
