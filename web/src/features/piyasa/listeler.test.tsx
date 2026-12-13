import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { MarkaListesi } from "./components/MarkaListesi";
import { ModelListesi } from "./components/ModelListesi";

function ciz(ui: React.ReactNode, yanitlar: Record<string, unknown>) {
  vi.stubGlobal("fetch", vi.fn(async (yol: string) => {
    const anahtar = Object.keys(yanitlar).find((k) => yol.startsWith(k));
    return new Response(JSON.stringify(anahtar ? yanitlar[anahtar] : []), { status: 200, headers: { "Content-Type": "application/json" } });
  }));
  render(<QueryClientProvider client={yeniSorguIstemcisi()}>{ui}</QueryClientProvider>);
}

afterEach(() => vi.unstubAllGlobals());

describe("Piyasa listeleri", () => {
  it("marka kartları modellere bağlanır", async () => {
    ciz(<MarkaListesi />, { "/api/piyasa/markalar": [
      { marka: "Renault", marka_anahtar: "renault", model_sayisi: 3, adet: 124 },
      { marka: "Fiat", marka_anahtar: "fiat", model_sayisi: 1, adet: 9 },
      { marka: "Geely", marka_anahtar: "geely", model_sayisi: 1, adet: 4 },
    ] });
    const renault = await screen.findByRole("link", { name: /Renault/ });
    expect(renault).toHaveAttribute("href", "/piyasa/renault");
    expect(renault).toHaveTextContent("3 model");
    expect(renault).toHaveTextContent("124 ilan");
    expect(renault.querySelector('[style*="/markalar/renault.svg"]')).not.toBeNull();
    const geely = screen.getByRole("link", { name: /Geely/ });
    expect(geely.querySelector("[style*='/markalar/']")).toBeNull();
    expect(geely).toHaveTextContent(/^G/);
    expect(screen.getByRole("link", { name: /Fiat/ })).toHaveAttribute("href", "/piyasa/fiat");
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Piyasa");
  });

  it("veri yoksa boş durum", async () => {
    ciz(<MarkaListesi />, { "/api/piyasa/markalar": [] });
    expect(await screen.findByText("Henüz kayıtlı ilan yok")).toBeInTheDocument();
  });

  it("model kartları özet sayfasına bağlanır", async () => {
    ciz(<ModelListesi marka="renault" />, { "/api/piyasa/modeller": [
      { marka: "Renault", model: "Clio", marka_anahtar: "renault", model_anahtar: "clio", adet: 80 },
    ] });
    const clio = await screen.findByRole("link", { name: /Clio/ });
    expect(clio).toHaveAttribute("href", "/piyasa/renault/clio");
    expect(clio).toHaveTextContent("80 ilan");
    expect(screen.getByRole("heading", { name: "Renault" })).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Renault logosu" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Tüm markalar/ })).toHaveAttribute("href", "/piyasa");
  });

  it("bilinmeyen markada boş durum", async () => {
    ciz(<ModelListesi marka="yok" />, { "/api/piyasa/modeller": [] });
    expect(await screen.findByText("Bu markada ilan yok")).toBeInTheDocument();
  });
});
