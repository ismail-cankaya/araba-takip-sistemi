import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MarkaLogosu } from "./components/MarkaLogosu";
import { basHarfler, LOGOLU_MARKALAR, markaLogosu } from "./logolar";

const KLASOR = join(process.cwd(), "public", "markalar");

describe("marka logoları", () => {
  it("listedeki her markanın dosyası projede var, listede olmayan svg yok", () => {
    for (const m of LOGOLU_MARKALAR) expect(existsSync(join(KLASOR, `${m}.svg`)), m).toBe(true);
    const dosyalar = readdirSync(KLASOR).filter((d) => d.endsWith(".svg")).map((d) => d.replace(/\.svg$/, ""));
    expect([...dosyalar].sort()).toEqual([...LOGOLU_MARKALAR].sort());
  });

  it("logo yolu yalnız bilinen markalar için", () => {
    expect(markaLogosu("renault")).toBe("/markalar/renault.svg");
    expect(markaLogosu("geely")).toBeNull();
    expect(markaLogosu("../renault")).toBeNull();
  });

  it("baş harfler", () => {
    expect(basHarfler("Alfa Romeo", "alfa-romeo")).toBe("AR");
    expect(basHarfler("Geely", "geely")).toBe("G");
    expect(basHarfler(null, "chery")).toBe("C");
    expect(basHarfler("çelik", "celik")).toBe("Ç");
  });

  it("logosu olan marka resim, olmayan baş harf gösterir", () => {
    render(<><MarkaLogosu anahtar="renault" ad="Renault" /><MarkaLogosu anahtar="alfa-romeo" ad="Alfa Romeo" /></>);
    const logo = screen.getByRole("img", { name: "Renault logosu" });
    expect(logo.querySelector('[style*="/markalar/renault.svg"]')).not.toBeNull();
    const yedek = screen.getByRole("img", { name: "Alfa Romeo" });
    expect(yedek).toHaveTextContent("AR");
  });
});
