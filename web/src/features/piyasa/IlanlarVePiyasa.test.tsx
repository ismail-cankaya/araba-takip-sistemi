import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { IlanlarVePiyasa } from "./components/IlanlarVePiyasa";

const replace = vi.fn();
let sorgu = "";
vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace, push: vi.fn(), back: vi.fn() }),
  usePathname: () => "/ilanlar",
  useSearchParams: () => new URLSearchParams(sorgu),
}));

const ozet = (adet: number, ek = {}) => ({
  adet, aktif_adet: adet - 1, model_sayisi: 2, medyan_fiyat: 650000, degisim_7: -2.5, degisim_30: 1.2, firsat: 3, yeni: 1, ...ek,
});
const OZETLER = {
  toplam: ozet(30),
  markalar: [
    { marka: "Renault", marka_anahtar: "renault", ...ozet(20, { medyan_fiyat: 600000 }) },
    { marka: "Fiat", marka_anahtar: "fiat", ...ozet(10, { firsat: 0 }) },
  ],
};

let fetchSahte: ReturnType<typeof vi.fn>;
beforeEach(() => {
  sorgu = "";
  replace.mockClear();
  window.history.replaceState(null, "", "/ilanlar");
  fetchSahte = vi.fn(async (yol: string) => {
    const u = new URL(yol, "http://x");
    const govde = u.pathname === "/api/piyasa/marka-ozetleri" ? OZETLER
      : u.pathname === "/api/piyasa/modeller"
        ? [{ marka: "Renault", model: "Clio", marka_anahtar: "renault", model_anahtar: "clio", adet: 12 }]
        : u.pathname === "/api/ilanlar" ? { toplam: 0, ogeler: [], hasar_gizlenen: 0 } : [];
    return new Response(JSON.stringify(govde), { status: 200, headers: { "Content-Type": "application/json" } });
  });
  vi.stubGlobal("fetch", fetchSahte);
});
afterEach(() => vi.unstubAllGlobals());

const ciz = () => render(<QueryClientProvider client={yeniSorguIstemcisi()}><IlanlarVePiyasa /></QueryClientProvider>);

describe("İlanlar ve piyasa", () => {
  it("sekmeler: önce Tüm ilanlar, sonra ilan sayısına göre markalar; tümünde özet şeridi", async () => {
    ciz();
    const sekmeler = await screen.findAllByRole("tab");
    expect(sekmeler.map((s) => s.textContent)).toEqual(["Tüm ilanlar30", "Renault20", "Fiat10"]);
    expect(sekmeler[0]).toHaveAttribute("aria-selected", "true");
    const panel = screen.getByRole("tabpanel");
    expect(within(panel).getByText("650.000 ₺")).toBeInTheDocument();
    expect(within(panel).getByText("−%2,5")).toBeInTheDocument();
    expect(within(panel).getByText("29 yayında")).toBeInTheDocument();
  });

  it("marka seçilince adrese yazılır, model ve yıl temizlenir", async () => {
    sorgu = "model=clio&yil=2010&durum=yeni";
    window.history.replaceState(null, "", `/ilanlar?${sorgu}`);
    ciz();
    await userEvent.click(await screen.findByRole("tab", { name: /Renault/ }));
    expect(replace).toHaveBeenCalledWith("/ilanlar?durum=yeni&marka=renault", { scroll: false });
  });

  it("seçili markada piyasa: model kartları model sayfasına gider, liste o markayla istenir", async () => {
    sorgu = "marka=renault";
    ciz();
    expect(await screen.findByRole("tab", { name: /Renault/ })).toHaveAttribute("aria-selected", "true");
    expect(await screen.findByRole("link", { name: /Clio/ })).toHaveAttribute("href", "/piyasa/renault/clio");
    expect(screen.getByText("600.000 ₺")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Renault ilanları" })).toBeInTheDocument();
    const ilanIstegi = fetchSahte.mock.calls.map(([y]) => String(y)).find((y) => y.startsWith("/api/ilanlar?"));
    expect(new URLSearchParams(ilanIstegi!.split("?")[1]).get("marka_anahtar")).toBe("renault");
  });

  it("değişim hesaplanamıyorsa veri az yazar", async () => {
    vi.stubGlobal("fetch", vi.fn(async (yol: string) => {
      const govde = yol.startsWith("/api/piyasa/marka-ozetleri") ? { toplam: ozet(5, { degisim_7: null }), markalar: [] }
        : yol.startsWith("/api/ilanlar") ? { toplam: 0, ogeler: [], hasar_gizlenen: 0 } : [];
      return new Response(JSON.stringify(govde), { status: 200, headers: { "Content-Type": "application/json" } });
    }));
    ciz();
    expect(await screen.findByText("Değişim için veri az")).toBeInTheDocument();
  });

  it("fırsat kutusu listeyi fırsatlara süzer", async () => {
    ciz();
    await userEvent.click(await screen.findByRole("button", { name: /Fırsat/ }));
    expect(replace).toHaveBeenCalledWith("/ilanlar?durum=firsat", { scroll: false });
  });

  it("listede olmayan marka adreste kalırsa boş durum gösterilir", async () => {
    sorgu = "marka=yok";
    ciz();
    expect(await screen.findByText("Bu markada gösterilecek ilan yok")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /yok/ })).toHaveAttribute("aria-selected", "true");
  });

  it("klavyeyle sekmeler arasında gezilir", async () => {
    ciz();
    (await screen.findAllByRole("tab"))[0].focus();
    await userEvent.keyboard("{ArrowRight}");
    expect(replace).toHaveBeenCalledWith("/ilanlar?marka=renault", { scroll: false });
  });
});
