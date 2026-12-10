import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { TercihlerEkrani } from "./components/TercihlerEkrani";

const dolu = {
  kurallar: { renkler: ["Beyaz"], iller: [], satici_tipleri: ["galeri"], km_ust: 200000, sapma_ust: null, hasarli: false },
  nedenler: { Rengi: 2 }, takip_sayisi: 3, red_sayisi: 4, puan_hazir: false, gereken: 5,
};
const bos = { ...dolu, kurallar: { renkler: [], iller: [], satici_tipleri: [], km_ust: null, sapma_ust: null, hasarli: false }, nedenler: {} };

afterEach(() => vi.unstubAllGlobals());

describe("TercihlerEkrani", () => {
  it("Sıfırla DELETE gönderir, sonra boş durum", async () => {
    let silindi = false;
    const f = vi.fn(async (_y: string, i?: RequestInit) => {
      if (i?.method === "DELETE") { silindi = true; return new Response(null, { status: 204 }); }
      return new Response(JSON.stringify(silindi ? bos : dolu), { status: 200, headers: { "Content-Type": "application/json" } });
    });
    vi.stubGlobal("fetch", f);
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><TercihlerEkrani /></QueryClientProvider>);
    expect(await screen.findByText("Beyaz istemiyorsunuz")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Kuralları sıfırla" }));
    await userEvent.click(screen.getByRole("button", { name: "Evet, sıfırla" }));
    expect(f.mock.calls.some(([y, i]) => y === "/api/tercihler" && i?.method === "DELETE")).toBe(true);
    expect(await screen.findByText(/Henüz kural yok/)).toBeInTheDocument();
  });
});
