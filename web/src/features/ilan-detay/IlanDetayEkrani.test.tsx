import { QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ornekIlan } from "@/features/ilanlar/IlanKarti.test";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { IlanDetayEkrani } from "./components/IlanDetayEkrani";
import { komsulariBul } from "./komsular";

const router = vi.hoisted(() => ({ back: vi.fn(), push: vi.fn(), replace: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => "/ilanlar/5" }));

const detay = {
  id: 5, kaynak: "arabam", kaynak_ilan_no: "999", url: "https://www.arabam.com/ilan/x-999", model_adi: "Fiat Egea 1.4",
  marka: "Fiat", model: "Egea", seri: null, yil: 2018, km: 98000, yakit: "benzin_lpg", vites: "duz", renk: "Beyaz",
  son_fiyat: 640000, ilk_fiyat: 640000, onceki_fiyat: null, dusus_yuzde: null, il: "Ankara", ilce: "Çankaya",
  satici_tipi: "galeri", resim_url: null, ilan_tarihi: null, ilk_gorulme: "2026-12-08T08:00:00Z",
  son_gorulme: "2026-12-10T08:00:00Z", gun: 2, yeni: false, takip: false, ilgilenmiyorum: false, adil_deger: null,
  sapma_yuzde: null, arac_ilan_sayisi: 1, ilgilenmeme_nedeni: null, satildi: false, kisisel_puan: null, uymayan: [],
  notu: null, fiyat_gecmisi: [{ zaman: "2026-12-08T08:00:00Z", fiyat: 640000, ilan_id: 5, kaynak: "arabam" }],
  aramalar: [{ id: 1, ad: "Egea" }], ayni_arac: [], olasi_ayni: [], arac_gun: 2, degerleme: null,
  degerleme_yetersiz: { orneklem: 12, gereken: 30 }, aciklama: null,
};
const maliyet = {
  yillik_km: 15000, yillik_toplam: 98000, aylik: 8167, km_basi: 6.5, eksik: [],
  kalemler: [{ anahtar: "yakit", ad: "Yakıt", tutar: 60000, aciklama: "LPG" }],
};

let fetchSahte: ReturnType<typeof vi.fn>;
let liste: { toplam: number; ogeler: ReturnType<typeof ornekIlan>[] };
beforeEach(() => {
  router.replace.mockClear();
  liste = { toplam: 3, ogeler: [4, 5, 6].map((id) => ornekIlan({ id, model_adi: `İlan ${id}` })) };
  fetchSahte = vi.fn(async (yol: string, init?: RequestInit) => {
    const govde = (v: unknown) => new Response(JSON.stringify(v), { status: 200, headers: { "Content-Type": "application/json" } });
    if (yol.includes("/maliyet")) return govde(maliyet);
    if (yol.includes("/sorular")) return govde({ kural: ["Tramer kaydı var mı?"], ai: null, ai_kullanilabilir: false });
    if (yol.includes("/raporlar")) return govde([]);
    if (yol.includes("/pazarlik")) return govde({ indirim_yuzde: 5, acilis: 600000, hedef: 610000, vazgecme: 630000, gerekceler: [] });
    if (yol.startsWith("/api/ilanlar?")) return govde(liste);
    if (init?.method === "PATCH") return govde({ ...detay, ...JSON.parse(String(init.body)) });
    return govde(detay);
  });
  vi.stubGlobal("fetch", fetchSahte);
});
afterEach(() => vi.unstubAllGlobals());

const ciz = (l = "") =>
  render(<QueryClientProvider client={yeniSorguIstemcisi()}><IlanDetayEkrani id={5} liste={l} /></QueryClientProvider>);

describe("İlan detayı", () => {
  it("değerleme yetersizse örnek sayısını gösterir", async () => {
    ciz();
    expect(await screen.findByRole("heading", { level: 1, name: "Fiat Egea 1.4" })).toBeInTheDocument();
    expect(screen.getAllByText("Piyasa değeri için 12/30 ilan").length).toBeGreaterThan(0);
  });

  it("Maliyet sekmesi içeriği gösterir", async () => {
    ciz();
    await userEvent.click(await screen.findByRole("tab", { name: "Maliyet" }));
    expect(await screen.findByText("Yakıt")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Maliyet" })).toHaveAttribute("aria-selected", "true");
  });

  it("Takip et PATCH gönderir", async () => {
    ciz();
    await screen.findByRole("heading", { level: 1 });
    const eylem = screen.getAllByRole("button", { name: "Takip et" })[0];
    await userEvent.click(eylem);
    const patch = fetchSahte.mock.calls.find(([, i]) => i?.method === "PATCH");
    expect(patch?.[0]).toBe("/api/ilanlar/5");
    expect(JSON.parse(String(patch?.[1]?.body))).toEqual({ takip: true });
  });

  it("satıcıya sorulacaklar özet sekmesinde", async () => {
    ciz();
    const bolum = await screen.findByRole("region", { name: "Satıcıya sorulacaklar" });
    expect(await within(bolum).findByText("Tramer kaydı var mı?")).toBeInTheDocument();
  });
});

describe("Önceki / sonraki ilan", () => {
  it("geldiği listenin sırasıyla komşu ilana gider", async () => {
    ciz("durum=yeni");
    await screen.findByRole("heading", { level: 1 });
    const [sonraki] = await screen.findAllByRole("button", { name: "Sonraki ilan" });
    expect(screen.getAllByText("2 / 3").length).toBeGreaterThan(0);
    expect(fetchSahte.mock.calls.some(([y]) => String(y).startsWith("/api/ilanlar?durum=yeni"))).toBe(true);
    await userEvent.click(sonraki);
    expect(router.replace).toHaveBeenLastCalledWith("/ilanlar/6?durum=yeni");
    await userEvent.click(screen.getAllByRole("button", { name: "Önceki ilan" })[0]);
    expect(router.replace).toHaveBeenLastCalledWith("/ilanlar/4?durum=yeni");
  });

  it("ok tuşlarıyla gezilir, yazı alanında tuşlar yazıya kalır", async () => {
    ciz();
    await screen.findAllByRole("button", { name: "Sonraki ilan" });
    fireEvent.keyDown(window, { key: "ArrowRight" });
    expect(router.replace).toHaveBeenLastCalledWith("/ilanlar/6");
    router.replace.mockClear();
    const alan = document.createElement("textarea");
    document.body.appendChild(alan);
    fireEvent.keyDown(alan, { key: "ArrowLeft" });
    expect(router.replace).not.toHaveBeenCalled();
    alan.remove();
  });

  it("ilk ilanda önceki düğmesi kapalı", async () => {
    liste.ogeler = liste.ogeler.slice(1);
    ciz();
    expect((await screen.findAllByRole("button", { name: "Sonraki ilan" }))[0]).toBeEnabled();
    for (const d of screen.getAllByRole("button", { name: "Önceki ilan" })) expect(d).toBeDisabled();
  });

  it("listede olmayan ilanda düğme göstermez", async () => {
    liste.ogeler = liste.ogeler.filter((i) => i.id !== 5);
    ciz();
    await screen.findByRole("heading", { level: 1 });
    expect(screen.queryByRole("button", { name: "Sonraki ilan" })).not.toBeInTheDocument();
  });
});

describe("komsulariBul", () => {
  const l = [1, 2, 3].map((id) => ornekIlan({ id }));
  it("ilanın iki yanını verir", () => {
    const k = komsulariBul(l, 2, null);
    expect([k.i, k.onceki?.id, k.sonraki?.id]).toEqual([1, 1, 3]);
  });
  it("listeden düşen ilanda bıraktığı yeri kullanır", () => {
    const k = komsulariBul([l[0], l[2]], 2, 1);
    expect([k.i, k.onceki?.id, k.sonraki?.id]).toEqual([null, 1, 3]);
  });
});
