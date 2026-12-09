import { describe, expect, it } from "vitest";
import { piyasaKonumu, piyasaMetni, piyasaSinifi } from "./piyasa";

describe("piyasa göstergesi", () => {
  it("konum", () => {
    expect(piyasaKonumu(0)).toBe(50);
    expect(piyasaKonumu(-11)).toBe(22.5);
    expect(piyasaKonumu(-40)).toBe(2);
    expect(piyasaKonumu(40)).toBe(98);
  });

  it("sınıf", () => {
    expect(piyasaSinifi(-5)).toBe("ucuz");
    expect(piyasaSinifi(4.9)).toBe("notr");
    expect(piyasaSinifi(5)).toBe("pahali");
  });

  it("metin", () => {
    expect(piyasaMetni(-11.4)).toBe("Piyasanın %11 altında");
    expect(piyasaMetni(4.2)).toBe("Piyasanın %4 üstünde");
    expect(piyasaMetni(0.4)).toBe("Piyasa değerinde");
  });
});
