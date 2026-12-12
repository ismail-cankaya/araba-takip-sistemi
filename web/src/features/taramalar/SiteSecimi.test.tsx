import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { SiteSecimi } from "./components/SiteSecimi";

const ayar = {
  siteler: { arabam: true, sahibinden: false }, sayfa_bekleme: [8, 20], detay_bekleme: [15, 40], en_az_aralik_saat: 2,
  gunluk_sayfa: 40, gunluk_detay: 150, sessiz_baslangic: "00:00", sessiz_bitis: "07:00", kullanici_bekleme_dk: 30,
};

const json = (govde: unknown, status = 200) =>
  new Response(JSON.stringify(govde), { status, headers: { "Content-Type": "application/json" } });

let f: ReturnType<typeof vi.fn>;
beforeEach(() => {
  f = vi.fn(async (_y: string, i?: RequestInit) => (i?.method === "PUT" ? json(JSON.parse(String(i.body))) : json(ayar)));
  vi.stubGlobal("fetch", f);
});
afterEach(() => vi.unstubAllGlobals());

const ciz = () => render(<QueryClientProvider client={yeniSorguIstemcisi()}><SiteSecimi /></QueryClientProvider>);

describe("SiteSecimi", () => {
  it("kayıtlı durumu tiklerle gösterir", async () => {
    ciz();
    expect(await screen.findByRole("checkbox", { name: "arabam.com" })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: "sahibinden.com" })).not.toBeChecked();
  });

  it("tiklenince diğer ayarları koruyarak hemen kaydeder", async () => {
    ciz();
    await userEvent.click(await screen.findByRole("checkbox", { name: "sahibinden.com" }));
    await waitFor(() => expect(f.mock.calls.some(([, i]) => i?.method === "PUT")).toBe(true));
    const put = f.mock.calls.find(([, i]) => i?.method === "PUT");
    expect(put?.[0]).toBe("/api/taramalar/ayarlar");
    expect(JSON.parse(String(put?.[1]?.body))).toEqual({ ...ayar, siteler: { arabam: true, sahibinden: true } });
    expect(screen.getByRole("checkbox", { name: "sahibinden.com" })).toBeChecked();
  });

  it("kaydedilemezse eski hâline döner ve hatayı gösterir", async () => {
    f.mockImplementation(async (_y: string, i?: RequestInit) =>
      i?.method === "PUT" ? json({ detail: "Sunucu hatası" }, 500) : json(ayar));
    ciz();
    await userEvent.click(await screen.findByRole("checkbox", { name: "arabam.com" }));
    expect(await screen.findByText(/Sunucu hatası/)).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: "arabam.com" })).toBeChecked();
  });

  it("iki site de kapalıysa uyarır", async () => {
    f.mockImplementation(async (_y: string, i?: RequestInit) =>
      i?.method === "PUT" ? json(JSON.parse(String(i.body))) : json({ ...ayar, siteler: { arabam: false, sahibinden: false } }));
    ciz();
    expect(await screen.findByText(/Hiçbir site taranmıyor/)).toBeInTheDocument();
  });
});
