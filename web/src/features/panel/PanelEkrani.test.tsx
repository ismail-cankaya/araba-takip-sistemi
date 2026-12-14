import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { PanelEkrani } from "./components/PanelEkrani";
import type { PanelFirsati, PanelVerisi } from "./types";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push, replace: vi.fn() }) }));

const ozet = (adet: number, ek = {}) => ({
  adet, aktif_adet: adet, model_sayisi: 2, medyan_fiyat: 500000, degisim_7: -1.5, degisim_30: 2.25, firsat: 4, yeni: 2, ...ek,
});
const PIYASA = {
  toplam: ozet(40),
  markalar: [{ marka: "Renault", marka_anahtar: "renault", ...ozet(30) },
             { marka: "Alfa Romeo", marka_anahtar: "alfa-romeo", ...ozet(10, { degisim_7: null, firsat: 0 }) }],
};

const firsat = (id: number, ek: Partial<PanelFirsati> = {}) => ({
  id, kaynak: "arabam", kaynak_ilan_no: String(id), url: "", model_adi: `Renault Clio ${id}`, marka: "Renault", model: "Clio",
  seri: null, yil: 2015, km: 120000, yakit: null, vites: null, renk: null, son_fiyat: 400000, ilk_fiyat: 400000,
  onceki_fiyat: null, dusus_yuzde: null, il: "İzmir", ilce: null, satici_tipi: null, resim_url: null, ilan_tarihi: null,
  ilk_gorulme: "2026-12-10T00:00:00Z", son_gorulme: "2026-12-14T00:00:00Z", gun: 4, yeni: false, takip: false,
  ilgilenmiyorum: false, adil_deger: 460000, sapma_yuzde: -12.4, arac_ilan_sayisi: 1, ilgilenmeme_nedeni: null,
  satildi: false, kisisel_puan: null, uymayan: [], hasar: null, hasar_ihlal: [], detay_eksik: false, rozetler: [], ...ek,
}) as PanelFirsati;

const yarin0900 = () => {
  const gun = new Date(Date.now() + 86_400_000).toLocaleDateString("sv-SE", { timeZone: "Europe/Istanbul" });
  return `${gun}T06:00:00Z`;
};

const veri = (d: Partial<PanelVerisi> = {}): PanelVerisi => ({
  yeni_sayisi: 12, dusen_sayisi: 3, firsat_sayisi: 2, firsatlar: [], eksik_detay_sayisi: 0, son_taramalar: [], aktif_tarama: null,
  sonraki_tarama: null, ...d,
});

function ciz(v: PanelVerisi) {
  vi.stubGlobal("fetch", vi.fn(async (yol: string) => new Response(
    JSON.stringify(yol.startsWith("/api/panel") ? v : yol.startsWith("/api/piyasa/marka-ozetleri") ? PIYASA : []), { status: 200, headers: { "Content-Type": "application/json" } })));
  render(<QueryClientProvider client={yeniSorguIstemcisi()}><PanelEkrani /></QueryClientProvider>);
}

afterEach(() => vi.unstubAllGlobals());

describe("Ana sayfa", () => {
  it("sayılar ilan filtrelerine bağlanır", async () => {
    ciz(veri());
    expect(await screen.findByRole("link", { name: /Yeni ilanlar\s*12/ })).toHaveAttribute("href", "/ilanlar?durum=yeni");
    expect(screen.getByRole("link", { name: /Fiyatı düşen\s*3/ })).toHaveAttribute("href", "/ilanlar?durum=dusen");
    expect(screen.getByRole("link", { name: "Tüm fırsatlar (2)" })).toHaveAttribute("href", "/ilanlar?durum=firsat");
  });

  it("fırsat kartları: ucuzluk ve risk rozetleri, ilana bağlanır", async () => {
    ciz(veri({ firsatlar: [firsat(7, { rozetler: [
      { tur: "kullanim", metin: "Taksi çıkması", ton: "kotu", aciklama: "taksiden çıkma" },
      { tur: "tramer", metin: "Tramersiz", ton: "iyi", aciklama: null }] })] }));
    const kart = await screen.findByRole("link", { name: /Renault Clio 7/ });
    expect(kart).toHaveAttribute("href", "/ilanlar/7");
    expect(within(kart).getByText("piyasanın %12 altında")).toBeInTheDocument();
    expect(within(kart).getByText("Taksi çıkması").closest("li")).toHaveAttribute("title", "taksiden çıkma");
    expect(within(kart).getByText("Tramersiz")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Tüm fırsatlar (2)" })).toHaveAttribute("href", "/ilanlar?durum=firsat");
  });

  it("fırsat yoksa ne olduğunu söyler", async () => {
    ciz(veri());
    expect(await screen.findByText("Detayı tam fırsat yok")).toBeInTheDocument();
  });

  it("genel piyasa ve marka tablosu; satır markanın ilanlarına gider", async () => {
    ciz(veri());
    const tablo = await screen.findByRole("table");
    const satirlar = within(tablo).getAllByRole("row");
    expect(within(satirlar[1]).getByRole("link", { name: "Renault" })).toHaveAttribute("href", "/ilanlar?marka=renault");
    expect(within(satirlar[1]).getByText("−%1,5")).toBeInTheDocument();
    expect(within(satirlar[1]).getByText("+%2,3")).toBeInTheDocument();
    await userEvent.click(within(satirlar[2]).getAllByRole("cell")[0]);
    expect(push).toHaveBeenCalledWith("/ilanlar?marka=alfa-romeo");
    expect(screen.getByRole("link", { name: /Yeni ilanlar/ })).toHaveAttribute("href", "/ilanlar?durum=yeni");
    expect(screen.getAllByText("500.000 ₺").length).toBeGreaterThan(0);
  });

  it("son taramalar ve eksik detay", async () => {
    ciz(veri({ eksik_detay_sayisi: 9, son_taramalar: [{
      id: 1, arama_id: 1, arama_adi: "Clio", site: "arabam", mod: "hizli", tetikleyen: "elle", durum: "hata", sebep: null,
      ilerleme: null, devam_istendi: false, iptal_istendi: false, planlanan: "2026-12-14T08:00:00Z", baslangic: null,
      bitis: "2026-12-14T08:05:00Z", sayfa_sayisi: 2, ilan_okunan: 40, yeni: 3, fiyat_degisen: 0, detay_acilan: 0,
      analiz_edilen: 0, aciklama_okunamayan: 0 }] }));
    const bolum = (await screen.findByRole("heading", { name: "Son taramalar" })).closest("section")!;
    expect(within(bolum).getByText("Clio")).toBeInTheDocument();
    expect(within(bolum).getByText("hata")).toBeInTheDocument();
    expect(within(bolum).getByText("9")).toBeInTheDocument();
    expect(within(bolum).getByRole("link", { name: "Eksik detayları tara" })).toHaveAttribute("href", "/taramalar");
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
