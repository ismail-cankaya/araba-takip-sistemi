import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiHatasi } from "./istemci";

const yanit = (durum: number, govde?: unknown) =>
  new Response(govde === undefined ? null : JSON.stringify(govde), {
    status: durum, headers: { "Content-Type": "application/json" },
  });

afterEach(() => vi.unstubAllGlobals());

describe("api istemcisi", () => {
  it("hata gövdesini ve durumunu taşır", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(yanit(409, { detail: "x", zorla_gerekli: true })));
    const hata = (await api("/api/taramalar").catch((e) => e)) as ApiHatasi;
    expect(hata).toBeInstanceOf(ApiHatasi);
    expect(hata.durum).toBe(409);
    expect(hata.message).toBe("x");
    expect((hata.govde as { zorla_gerekli: boolean }).zorla_gerekli).toBe(true);
  });

  it("204 için undefined, 200 için JSON döner", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(yanit(204)).mockResolvedValueOnce(yanit(200, { a: 1 })));
    expect(await api("/api/x", { method: "DELETE" })).toBeUndefined();
    expect(await api("/api/x")).toEqual({ a: 1 });
  });

  it("detail metin değilse JSON olarak yazar", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(yanit(422, { detail: [{ msg: "yanlış" }] })));
    const hata = (await api("/api/x").catch((e) => e)) as ApiHatasi;
    expect(hata.message).toContain("yanlış");
  });
});
