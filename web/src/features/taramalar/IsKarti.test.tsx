import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { IsKarti } from "./components/IsKarti";
import { TaramaGecmisi } from "./components/TaramaGecmisi";
import type { TaramaIsi } from "./types";

const is = (d: Partial<TaramaIsi> = {}): TaramaIsi => ({
  id: 11, arama_id: 1, arama_adi: "Clio", site: "sahibinden", mod: "hizli", tetikleyen: "program", durum: "calisiyor",
  sebep: null, ilerleme: "sayfa 2/3", devam_istendi: false, iptal_istendi: false, planlanan: "2026-12-10T06:00:00Z",
  baslangic: "2026-12-10T06:00:10Z", bitis: null, sayfa_sayisi: 2, ilan_okunan: 100, yeni: 7, fiyat_degisen: 2,
  detay_acilan: 0, analiz_edilen: 0, aciklama_okunamayan: 0, ...d,
});

const ciz = (c: React.ReactNode) => render(<QueryClientProvider client={yeniSorguIstemcisi()}>{c}</QueryClientProvider>);
afterEach(() => vi.unstubAllGlobals());

describe("IsKarti", () => {
  it("sizi bekleyen iş: Devam ve canlı görünüm; Devam POST eder", async () => {
    const f = vi.fn().mockResolvedValue(new Response(JSON.stringify(is()), { status: 200, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", f);
    ciz(<IsKarti is={is({ durum: "kullanici_bekleniyor", sebep: "Doğrulama kutusu çıktı" })} />);
    expect(screen.getByText("Doğrulama kutusu çıktı")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Canlı görünümü aç/ })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Devam" }));
    expect(f.mock.calls[0][0]).toBe("/api/taramalar/11/devam");
    expect(f.mock.calls[0][1].method).toBe("POST");
  });

  it("çalışan iş: ilerleme ve İptal", () => {
    ciz(<IsKarti is={is()} />);
    expect(screen.getByText(/sayfa 2\/3/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "İptal" })).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "67");
  });
});

describe("TaramaGecmisi", () => {
  it("sayaçları gösterir", () => {
    ciz(<TaramaGecmisi isler={[is({ durum: "bitti", sayfa_sayisi: 3, ilan_okunan: 150 })]} />);
    expect(screen.getAllByText("3 sayfa · 150 ilan · 7 yeni · 2 fiyat değişen").length).toBeGreaterThan(0);
  });
});
