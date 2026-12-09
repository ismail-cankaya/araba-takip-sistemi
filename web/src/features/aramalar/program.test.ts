import { describe, expect, it } from "vitest";
import { gunMetni, programOzeti } from "./program";

describe("program özeti", () => {
  it("gün grupları", () => {
    expect(gunMetni([0, 1, 2, 3, 4])).toBe("hafta içi");
    expect(gunMetni([5, 6])).toBe("hafta sonu");
    expect(gunMetni([0, 1, 2, 3, 4, 5, 6])).toBe("her gün");
    expect(gunMetni([2, 0])).toBe("Pzt, Çar");
  });

  it("satırlar", () => {
    expect(programOzeti([{ gunler: [0, 1, 2, 3, 4], saat: "09:00", mod: "hizli", siteler: ["arabam"] }]))
      .toBe("hafta içi 09:00 hızlı (arabam.com)");
    expect(programOzeti([
      { gunler: [5, 6], saat: "10:30", mod: "detayli", siteler: ["arabam", "sahibinden"] },
      { gunler: [0], saat: "21:00", mod: "hizli", siteler: ["sahibinden"] },
    ])).toBe("hafta sonu 10:30 detaylı (arabam.com, sahibinden.com) · Pzt 21:00 hızlı (sahibinden.com)");
    expect(programOzeti([])).toBe("program yok");
  });
});
