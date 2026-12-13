import { describe, expect, it } from "vitest";
import { egilimMetni } from "./egilim";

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
