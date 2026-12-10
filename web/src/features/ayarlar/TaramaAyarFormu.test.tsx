import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { TaramaAyarFormu } from "./components/TaramaAyarFormu";

const ayar = {
  siteler: { arabam: true, sahibinden: false }, sayfa_bekleme: [8, 20], detay_bekleme: [15, 40], en_az_aralik_saat: 2,
  gunluk_sayfa: 40, gunluk_detay: 150, sessiz_baslangic: "00:00", sessiz_bitis: "07:00", kullanici_bekleme_dk: 30,
};

let f: ReturnType<typeof vi.fn>;
beforeEach(() => {
  f = vi.fn(async (_y: string, i?: RequestInit) => new Response(i?.method === "PUT" ? String(i.body) : JSON.stringify(ayar),
    { status: 200, headers: { "Content-Type": "application/json" } }));
  vi.stubGlobal("fetch", f);
});
afterEach(() => vi.unstubAllGlobals());

describe("TaramaAyarFormu", () => {
  it("değişikliği PUT ile kaydeder", async () => {
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><TaramaAyarFormu /></QueryClientProvider>);
    const alan = await screen.findByLabelText("Site başına günlük sayfa sınırı");
    await userEvent.clear(alan);
    await userEvent.type(alan, "60");
    await userEvent.click(screen.getByRole("checkbox", { name: "sahibinden.com taransın" }));
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    const put = f.mock.calls.find(([, i]) => i?.method === "PUT");
    expect(put?.[0]).toBe("/api/taramalar/ayarlar");
    expect(JSON.parse(String(put?.[1]?.body))).toEqual({ ...ayar, gunluk_sayfa: 60, siteler: { arabam: true, sahibinden: true } });
    expect(await screen.findByText("Kaydedildi.")).toBeInTheDocument();
  });

  it("kaydettikten sonra değişiklik yapılınca Kaydedildi yazısını kaldırır", async () => {
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><TaramaAyarFormu /></QueryClientProvider>);
    const alan = await screen.findByLabelText("Site başına günlük sayfa sınırı");
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    expect(await screen.findByText("Kaydedildi.")).toBeInTheDocument();
    await userEvent.type(alan, "5");
    expect(screen.queryByText("Kaydedildi.")).not.toBeInTheDocument();
  });

  it("sessiz saatler eşitse kapalı der", async () => {
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><TaramaAyarFormu /></QueryClientProvider>);
    const bitis = await screen.findByLabelText("Sessiz saat bitişi");
    await userEvent.clear(bitis);
    await userEvent.type(bitis, "00:00");
    expect(screen.getByText(/Sessiz saatler kapalı/)).toBeInTheDocument();
  });
});
