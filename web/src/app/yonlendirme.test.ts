import { beforeEach, describe, expect, it, vi } from "vitest";

const redirect = vi.fn((yol: string) => { throw new Error(`yonlendi:${yol}`); });
vi.mock("next/navigation", () => ({ redirect: (yol: string) => redirect(yol) }));

const { default: PiyasaSayfasi } = await import("./piyasa/page");
const { default: RehberSayfasi } = await import("./rehber/[[...yol]]/page");
const { default: MarkaSayfasi } = await import("./piyasa/[marka]/page");

const sp = (o: Record<string, string> = {}) => Promise.resolve(o);
beforeEach(() => { redirect.mockClear(); });

describe("yönlendirmeler", () => {
  it("eski /piyasa?model=a/b model sayfasına gider", async () => {
    await expect(PiyasaSayfasi({ searchParams: sp({ model: "renault/clio" }) })).rejects.toThrow("yonlendi:/piyasa/renault/clio");
  });

  it("model parametresi yoksa İlanlar'a gider (Piyasa İlanlar'la birleşti)", async () => {
    await expect(PiyasaSayfasi({ searchParams: sp() })).rejects.toThrow("yonlendi:/ilanlar");
  });

  it("eski marka sayfası İlanlar'da o markanın sekmesine gider", async () => {
    await expect(MarkaSayfasi({ params: Promise.resolve({ marka: "alfa%20romeo" }) }))
      .rejects.toThrow("yonlendi:/ilanlar?marka=alfa+romeo");
  });

  it("/rehber adresleri: marka listesi ve marka İlanlar'a, model sayfası /piyasa'ya; yıl korunur", async () => {
    await expect(RehberSayfasi({ params: Promise.resolve({}), searchParams: sp() })).rejects.toThrow(/yonlendi:\/ilanlar$/);
    await expect(RehberSayfasi({ params: Promise.resolve({ yol: ["renault"] }), searchParams: sp() }))
      .rejects.toThrow("yonlendi:/ilanlar?marka=renault");
    await expect(RehberSayfasi({ params: Promise.resolve({ yol: ["renault", "clio"] }), searchParams: sp({ yil: "2010" }) }))
      .rejects.toThrow("yonlendi:/piyasa/renault/clio?yil=2010");
  });
});
