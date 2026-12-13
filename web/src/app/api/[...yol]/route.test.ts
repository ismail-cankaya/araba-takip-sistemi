import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { GET } from "./route";

afterEach(() => vi.unstubAllGlobals());

const istek = (basliklar: Record<string, string>) =>
  GET(new NextRequest("http://192.168.1.29:3000/api/piyasa/markalar", { headers: basliklar }),
      { params: Promise.resolve({ yol: ["piyasa", "markalar"] }) });

describe("API iletimi", () => {
  it("tarayıcının açtığı adresi API'ye bildirir", async () => {
    const fetchTaklidi = vi.fn(async () => new Response("[]", { status: 200 }));
    vi.stubGlobal("fetch", fetchTaklidi);
    await istek({ host: "192.168.1.29:3000" });
    const [, init] = fetchTaklidi.mock.calls[0] as unknown as [string, RequestInit];
    expect((init.headers as Record<string, string>)["X-Arayuz-Adresi"]).toBe("192.168.1.29:3000");
  });

  it("tailscale gibi bir ön sunucu varsa onun bildirdiği adres", async () => {
    const fetchTaklidi = vi.fn(async () => new Response("[]", { status: 200 }));
    vi.stubGlobal("fetch", fetchTaklidi);
    await istek({ host: "127.0.0.1:3000", "x-forwarded-host": "araba.tail1234.ts.net" });
    const [, init] = fetchTaklidi.mock.calls[0] as unknown as [string, RequestInit];
    expect((init.headers as Record<string, string>)["X-Arayuz-Adresi"]).toBe("araba.tail1234.ts.net");
  });
});
