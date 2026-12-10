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

  it("doğrulama hatalarını okunur Türkçe metne çevirir", async () => {
    const detail = [
      { type: "string_too_short", loc: ["body", "ad"], msg: "String should have at least 1 character", ctx: { min_length: 1 } },
      { type: "too_short", loc: ["body", "program", 0, "gunler"], msg: "List should have at least 1 item", ctx: { min_length: 1 } },
      { type: "value_error", loc: ["body", "saatler"], msg: "Value error, geçersiz saat: 25:00 (SS:DD olmalı)" },
      { type: "greater_than_equal", loc: ["body", "yillik_km"], msg: "Input should be greater than or equal to 1000", ctx: { ge: 1000 } },
      { type: "missing", loc: ["body", "program", 0, "mod"], msg: "Field required" },
    ];
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(yanit(422, { detail })));
    const hata = (await api("/api/x").catch((e) => e)) as ApiHatasi;
    expect(hata.message).toBe(
      "ad: boş olamaz; gunler: en az 1 seçim gerekli; saatler: geçersiz saat: 25:00 (SS:DD olmalı); yillik km: en az 1000 olmalı; mod: zorunlu",
    );
  });

  it("tanımadığı doğrulama hatasında sunucunun mesajını yazar", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(yanit(422, { detail: [{ type: "garip", loc: ["body", "x"], msg: "yanlış" }] })));
    const hata = (await api("/api/x").catch((e) => e)) as ApiHatasi;
    expect(hata.message).toBe("x: yanlış");
  });
});
