import { describe, expect, it } from "vitest";
import { egilimMetni } from "./egilim";
import { etkinModel } from "./types";

describe("egilimMetni", () => {
  it("veri yoksa söyler", () => expect(egilimMetni(null)).toBe("Eğilim için yeterli veri yok"));
  it("±%1 altı yatay", () => {
    expect(egilimMetni(0.4)).toBe("→ Yatay (ayda %0,4)");
    expect(egilimMetni(-0.9)).toBe("→ Yatay (ayda −%0,9)");
  });
  it("düşüş ve artış", () => {
    expect(egilimMetni(-2.1)).toBe("↘ Ayda %2,1 düşüyor");
    expect(egilimMetni(3)).toBe("↗ Ayda %3 artıyor");
  });
});

describe("etkinModel", () => {
  const m = (marka: string, model: string) => ({ marka, model, marka_anahtar: marka, model_anahtar: model, adet: 1 });
  const liste = [m("renault", "clio"), m("fiat", "egea")];
  it("adresteki model listede varsa onu seçer", () => expect(etkinModel("fiat/egea", liste)).toBe("fiat/egea"));
  it("adresteki model yoksa ya da boşsa ilk modele düşer", () => {
    expect(etkinModel("yok/boyle", liste)).toBe("renault/clio");
    expect(etkinModel(null, liste)).toBe("renault/clio");
  });
  it("modeller yüklenmeden boş döner", () => expect(etkinModel("fiat/egea", undefined)).toBe(""));
});
