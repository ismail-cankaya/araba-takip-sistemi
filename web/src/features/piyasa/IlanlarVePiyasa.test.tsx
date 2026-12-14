import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { IlanlarVePiyasa } from "./components/IlanlarVePiyasa";

const replace = vi.fn();
const push = vi.fn();
let sorgu = "";
vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace, push, back: vi.fn() }),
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
  sorgu = "liste=1";
  replace.mockClear();
  push.mockClear();
  localStorage.clear();
  window.history.replaceState(null, "", "/ilanlar?liste=1");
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
    expect(screen.queryByRole("list", { name: "Markalar" })).not.toBeInTheDocument();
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
    expect(replace).toHaveBeenCalledWith("/ilanlar?durum=firsat&liste=1", { scroll: false });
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

  it("ilk giriş: kare marka kartları, Tüm ilanlar kartı ve fırsat rozeti; seçim adrese yazılır", async () => {
    sorgu = "";
    ciz();
    const izgara = await screen.findByRole("list", { name: "Markalar" });
    expect(screen.queryByRole("tablist")).not.toBeInTheDocument();
    const kartlar = within(izgara).getAllByRole("button");
    expect(kartlar.map((k) => k.getAttribute("aria-label") ?? k.textContent?.slice(0, 11)))
      .toEqual(["Tüm ilanlar", "Renault: 20 ilan, 3 fırsat", "Fiat: 10 ilan"]);
    expect(within(kartlar[1]).getByText("600.000 ₺")).toBeInTheDocument();
    expect(within(kartlar[1]).getByText("−%2,5")).toBeInTheDocument();
    expect(within(kartlar[1]).getByText("3 fırsat")).toBeInTheDocument();
    expect(within(kartlar[2]).queryByText(/fırsat/)).not.toBeInTheDocument();
    await userEvent.click(kartlar[1]);
    expect(push).toHaveBeenCalledWith("/ilanlar?marka=renault");
    await userEvent.click(kartlar[0]);
    expect(push).toHaveBeenLastCalledWith("/ilanlar?liste=1");
    expect(fetchSahte.mock.calls.some(([y]) => String(y).startsWith("/api/ilanlar?"))).toBe(false);
  });

  it("ızgarada marka aranır ve ada göre sıralanır", async () => {
    sorgu = "";
    ciz();
    const izgara = await screen.findByRole("list", { name: "Markalar" });
    await userEvent.click(screen.getByRole("button", { name: "Ad" }));
    expect(within(izgara).getAllByRole("button").slice(1).map((k) => k.getAttribute("aria-label")?.split(":")[0]))
      .toEqual(["Fiat", "Renault"]);
    expect(localStorage.getItem("ilanlar-marka-siralamasi")).toBe("ad");
    await userEvent.type(screen.getByRole("searchbox", { name: "Marka ara" }), "ren");
    expect(within(izgara).getAllByRole("button").map((k) => k.getAttribute("aria-label")?.split(":")[0])).toEqual(["Renault"]);
    await userEvent.type(screen.getByRole("searchbox", { name: "Marka ara" }), "xyz");
    expect(screen.getByText(/eşleşen marka yok/)).toBeInTheDocument();
  });

  it("Tüm markalar düğmesi ızgarayı şeridin altında açar, seçim paneli kapatır", async () => {
    sorgu = "marka=fiat";
    ciz();
    const dugme = await screen.findByRole("button", { name: "Tüm markalar" });
    expect(dugme).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(dugme);
    const panel = screen.getByRole("region", { name: "Tüm markalar" });
    expect(within(panel).getByRole("button", { name: /^Fiat/ })).toHaveAttribute("aria-current", "true");
    await userEvent.click(within(panel).getByRole("button", { name: /^Renault/ }));
    expect(replace).toHaveBeenCalledWith("/ilanlar?marka=renault", { scroll: false });
    expect(screen.queryByRole("region", { name: "Tüm markalar" })).not.toBeInTheDocument();
  });

  it("son bakılan markalar şeridin başına sabitlenir", async () => {
    localStorage.setItem("ilanlar-son-markalar", "fiat,yok");
    sorgu = "marka=fiat";
    ciz();
    await screen.findByRole("tab", { name: /Fiat/ });
    expect(screen.getAllByRole("tab").map((s) => s.textContent)).toEqual(["Tüm ilanlar30", "Fiat10", "Renault20"]);
    expect(localStorage.getItem("ilanlar-son-markalar")).toBe("fiat,yok");
  });
});
