import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { AnalizKuyrugu } from "./components/AnalizKuyrugu";

afterEach(() => vi.unstubAllGlobals());

const j = (v: unknown, durum = 200) => new Response(JSON.stringify(v), { status: durum, headers: { "Content-Type": "application/json" } });
const ciz = () => render(<QueryClientProvider client={yeniSorguIstemcisi()}><AnalizKuyrugu /></QueryClientProvider>);
const KUYRUK = { fotograf_ilan: 12, fotograf: 230, aciklama: 4, risk: 0, calisiyor: false, otomatik: true,
  son_calisma: { baslangic: "2026-12-14T01:00:00Z", risk: 3, aciklama: 2, fotograf_ilan: 5, fotograf: 90, durdu: "Görsel model: ConnectError" } };

describe("Analiz kuyruğu", () => {
  it("bekleyenleri ve son çalışmanın durma nedenini gösterir, elle çalıştırır", async () => {
    const f = vi.fn(async (_y: string, i?: RequestInit) => (i?.method === "POST" ? j({ baslatildi: true }, 202) : j(KUYRUK)));
    vi.stubGlobal("fetch", f);
    ciz();
    expect(await screen.findByText("12 ilanda 230 fotoğraf · 4 açıklama bekliyor")).toBeInTheDocument();
    expect(screen.getByText(/durdu: Görsel model: ConnectError/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Şimdi çalıştır" }));
    expect(f.mock.calls.some(([y, i]) => y === "/api/analiz/kuyruk/calistir" && i?.method === "POST")).toBe(true);
  });

  it("çalışırken düğme kapalı, bekleyen yoksa düğme yok", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => j({ ...KUYRUK, calisiyor: true })));
    const { unmount } = ciz();
    expect(await screen.findByRole("status")).toHaveTextContent("Analiz sürüyor");
    expect(screen.getByRole("button", { name: "Şimdi çalıştır" })).toBeDisabled();
    unmount();
    vi.stubGlobal("fetch", vi.fn(async () => j({ ...KUYRUK, fotograf: 0, fotograf_ilan: 0, aciklama: 0, otomatik: false })));
    ciz();
    expect(await screen.findByText("Bekleyen analiz yok")).toBeInTheDocument();
    expect(screen.getByText(/Otomatik çalışma kapalı/)).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
