import { QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { FirsatListesi, firsatMetni } from "./components/FirsatListesi";
import { ModelOzeti } from "./components/ModelOzeti";
import type { FirsatIlani, ModelOzetVerisi } from "./types";

const replace = vi.fn();
let arama = "";
vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace, push: vi.fn() }),
  useSearchParams: () => new URLSearchParams(arama),
  usePathname: () => "/piyasa/renault/clio",
}));

const ozet: ModelOzetVerisi = {
  aktif_adet: 8, medyan_fiyat: 400000, haftalik: [], kalkan_adet: 1, ortalama_yayin_gun: 20,
  egilim: { durum: "yetersiz", aylik_yuzde: null, adet_degisim: null, hafta_sayisi: 1, yorum: "Eğilim için veri az." },
  dagilim: [
    ...[300000, 350000, 400000, 450000, 500000].map((f, n) => ({ ilan_id: n + 1, yil: 2014, km: 100000, fiyat: f, sapma_yuzde: null })),
    ...[210000, 230000, 250000].map((f, n) => ({ ilan_id: n + 10, yil: 2010, km: 200000, fiyat: f, sapma_yuzde: null })),
  ],
  yillar: [
    { yil: 2010, adet: 3, en_dusuk: 210000, dusuk_ust: null, ortanca: 230000, yuksek_alt: null, en_yuksek: 250000, az_veri: true },
    { yil: 2014, adet: 5, en_dusuk: 300000, dusuk_ust: 350000, ortanca: 400000, yuksek_alt: 450000, en_yuksek: 500000, az_veri: false },
  ],
};

const firsat = (id: number, d: Partial<FirsatIlani> = {}): FirsatIlani => ({
  id, kaynak: "arabam", kaynak_ilan_no: String(id), url: "", model_adi: `Renault Clio ${id}`, marka: "Renault", model: "Clio",
  seri: null, yil: 2014, km: 100000, yakit: null, vites: null, renk: null, son_fiyat: 400000, ilk_fiyat: 400000, onceki_fiyat: null,
  dusus_yuzde: null, il: null, ilce: null, satici_tipi: null, resim_url: null, ilan_tarihi: null, ilk_gorulme: "2026-12-01T00:00:00Z",
  son_gorulme: "2026-12-12T00:00:00Z", gun: 3, yeni: false, takip: false, ilgilenmiyorum: false, arac_ilan_sayisi: 1,
  satildi: false, uymayan: [], hasar: null, hasar_ihlal: [], detay_eksik: false, hasar_sinifi: "hasarsiz", sinif_sapma_yuzde: -5, fiyat_kategorisi: "uygun",
  sinif_orneklem: 20, az_veri: false, az_veri_nedeni: null, ...d,
} as FirsatIlani);

function fetchTaklidi(toplam: number) {
  vi.stubGlobal("fetch", vi.fn(async (yol: string) => {
    const u = new URL(yol, "http://x");
    let govde: unknown = [];
    if (u.pathname === "/api/piyasa") govde = ozet;
    if (u.pathname === "/api/piyasa/modeller") govde = [{ marka: "Renault", model: "Clio", marka_anahtar: "renault", model_anahtar: "clio", adet: 8 }];
    if (u.pathname === "/api/piyasa/firsatlar") {
      const sayfa = Number(u.searchParams.get("sayfa"));
      const ids = Array.from({ length: toplam }, (_, n) => n + 1).slice((sayfa - 1) * 10, sayfa * 10);
      govde = { ilanlar: ids.map((id) => firsat(id)), toplam, not: null };
    }
    return new Response(JSON.stringify(govde), { status: 200, headers: { "Content-Type": "application/json" } });
  }));
}

let gozlemci: ((g: { isIntersecting: boolean }[]) => void) | null = null;
beforeEach(() => {
  arama = "";
  replace.mockReset();
  gozlemci = null;
  vi.stubGlobal("IntersectionObserver", class {
    constructor(cb: (g: { isIntersecting: boolean }[]) => void) { gozlemci = cb; }
    observe() {}
    disconnect() {}
  });
});
afterEach(() => vi.unstubAllGlobals());

const ciz = (ui: React.ReactNode) => render(<QueryClientProvider client={yeniSorguIstemcisi()}>{ui}</QueryClientProvider>);

describe("model özeti", () => {
  it("yıl çipi adrese yazılır", async () => {
    fetchTaklidi(0);
    ciz(<ModelOzeti marka="renault" model="clio" />);
    fireEvent.click(await screen.findByRole("button", { name: "2010" }));
    expect(replace).toHaveBeenCalledWith("/piyasa/renault/clio?yil=2010", { scroll: false });
  });

  it("seçili yılın en düşük / ortanca / en yüksek fiyatı ve az veri uyarısı", async () => {
    arama = "yil=2010";
    fetchTaklidi(0);
    ciz(<ModelOzeti marka="renault" model="clio" />);
    const aralik = await screen.findByRole("region", { name: "2010 fiyat aralığı" });
    expect(within(aralik).getByText("210.000 ₺")).toBeInTheDocument();
    expect(within(aralik).getByText("230.000 ₺")).toBeInTheDocument();
    expect(within(aralik).getByText("250.000 ₺")).toBeInTheDocument();
    expect(screen.getByText(/Az veri: 2010 yılında yalnız 3 ilan/)).toBeInTheDocument();
  });

  it("tüm yıllarda az verili yıllar listelenir", async () => {
    fetchTaklidi(0);
    ciz(<ModelOzeti marka="renault" model="clio" />);
    expect(await screen.findByText(/Az veri: 2010 \(3 ilan\)/)).toBeInTheDocument();
  });

  it("tüm ilanları gör bağlantısı seçili yılı taşır", async () => {
    arama = "yil=2010";
    fetchTaklidi(0);
    ciz(<ModelOzeti marka="renault" model="clio" />);
    expect(await screen.findByRole("link", { name: /Tüm ilanları gör/ }))
      .toHaveAttribute("href", "/ilanlar?marka_anahtar=renault&model_anahtar=clio&yil=2010");
  });
});

describe("model özeti bölümleri", () => {
  it("geri bağlantısı markaya, ne zaman almalı ve haftalık grafik sayfada", async () => {
    fetchTaklidi(0);
    ciz(<ModelOzeti marka="renault" model="clio" />);
    expect(await screen.findByRole("heading", { name: "Ne zaman almalı?" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Haftalık medyan ilan fiyatı" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /renault/i })).toHaveAttribute("href", "/piyasa/renault");
  });
});

describe("fırsat sıralaması", () => {
  it("fırsat metni", () => {
    expect(firsatMetni(firsat(1, { hasar_sinifi: "degisenli", sinif_sapma_yuzde: -12.4, fiyat_kategorisi: "cok_uygun" })))
      .toBe("Çok uygun · değişenli benzerlerinden %12,4 ucuz");
    expect(firsatMetni(firsat(1, { sinif_sapma_yuzde: 5, fiyat_kategorisi: "pahali" })))
      .toBe("Pahalı · hasarsız benzerlerinden %5 pahalı");
  });

  it("önce 10 ilan, kaydırınca 10 daha; son sayfadan sonra yükleme yok", async () => {
    fetchTaklidi(25);
    ciz(<FirsatListesi marka="renault" model="clio" />);
    expect(await screen.findAllByRole("article")).toHaveLength(10);
    await act(async () => gozlemci?.([{ isIntersecting: true }]));
    await waitFor(() => expect(screen.getAllByRole("article")).toHaveLength(20));
    await act(async () => gozlemci?.([{ isIntersecting: true }]));
    await waitFor(() => expect(screen.getAllByRole("article")).toHaveLength(25));
    expect(screen.queryByRole("button", { name: "Daha fazla göster" })).not.toBeInTheDocument();
  });

  it("detayı eksik ilan sayısı ve Taramalar bağlantısı", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({
      ilanlar: [firsat(1)], toplam: 1, detay_eksik: 4, not: null }),
      { status: 200, headers: { "Content-Type": "application/json" } })));
    ciz(<FirsatListesi marka="renault" model="clio" />);
    expect(await screen.findByText(/4 ilanın detayı eksik, sıralamaya alınmadı/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Eksik detayları tara" })).toHaveAttribute("href", "/taramalar");
  });

  it("eksik yoksa not çıkmaz", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({
      ilanlar: [firsat(1)], toplam: 1, detay_eksik: 0, not: null }),
      { status: 200, headers: { "Content-Type": "application/json" } })));
    ciz(<FirsatListesi marka="renault" model="clio" />);
    await screen.findByRole("article");
    expect(screen.queryByText(/detayı eksik/)).not.toBeInTheDocument();
  });

  it("az veri rozeti ve nedeni", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({
      ilanlar: [firsat(1, { az_veri: true, az_veri_nedeni: "boyalı sınıfında yalnız 3 ilan" })], toplam: 1, not: null }),
      { status: 200, headers: { "Content-Type": "application/json" } })));
    ciz(<FirsatListesi marka="renault" model="clio" />);
    expect(await screen.findByText("Az veri")).toBeInTheDocument();
    expect(screen.getByText(/boyalı sınıfında yalnız 3 ilan/)).toBeInTheDocument();
  });
});
