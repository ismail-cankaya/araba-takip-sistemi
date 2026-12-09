import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { PanelEkrani } from "./components/PanelEkrani";
import type { PanelVerisi } from "./types";

const yarin0900 = () => {
  const gun = new Date(Date.now() + 86_400_000).toLocaleDateString("sv-SE", { timeZone: "Europe/Istanbul" });
  return `${gun}T06:00:00Z`;
};

const veri = (d: Partial<PanelVerisi> = {}): PanelVerisi => ({
  yeni_sayisi: 12, dusen_sayisi: 3, firsat_sayisi: 2, dusenler: [], yeniler: [], aktif_tarama: null,
  sonraki_tarama: null, ...d,
});

function ciz(v: PanelVerisi) {
  vi.stubGlobal("fetch", vi.fn(async (yol: string) => new Response(
    JSON.stringify(yol.startsWith("/api/panel") ? v : []), { status: 200, headers: { "Content-Type": "application/json" } })));
  render(<QueryClientProvider client={yeniSorguIstemcisi()}><PanelEkrani /></QueryClientProvider>);
}

afterEach(() => vi.unstubAllGlobals());

describe("Ana sayfa", () => {
  it("sayılar ilan filtrelerine bağlanır", async () => {
    ciz(veri());
    expect(await screen.findByRole("link", { name: "12 yeni ilan" })).toHaveAttribute("href", "/ilanlar?durum=yeni");
    expect(screen.getByRole("link", { name: "3 fiyatı düştü" })).toHaveAttribute("href", "/ilanlar?durum=dusen");
    expect(screen.getByRole("link", { name: "2 piyasanın altında" })).toHaveAttribute("href", "/ilanlar?durum=firsat");
  });

  it("düşen yoksa ne olduğunu söyler", async () => {
    ciz(veri({ dusen_sayisi: 0 }));
    expect(await screen.findByText("Fiyatı düşen ilan yok")).toBeInTheDocument();
  });

  it("sonraki tarama zamanı ve modu", async () => {
    ciz(veri({ sonraki_tarama: { arama_adi: "Egea", zaman: yarin0900(), mod: "hizli" } }));
    expect(await screen.findByText("Sonraki tarama: yarın 09:00, hızlı")).toBeInTheDocument();
  });

  it("otomatik tarama yoksa aramalara yönlendirir", async () => {
    ciz(veri());
    expect(await screen.findByText("Otomatik tarama kapalı")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Programı aç" })).toHaveAttribute("href", "/aramalar");
  });
});
