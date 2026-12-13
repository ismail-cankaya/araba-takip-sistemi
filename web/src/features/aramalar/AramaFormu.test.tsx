import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { AramaFormu } from "./components/AramaFormu";
import { bosFiltreler } from "./types";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push, back: vi.fn(), refresh: vi.fn() }) }));

const meta = {
  yakitlar: [{ anahtar: "benzin_lpg", ad: "Benzin+LPG" }], vitesler: [{ anahtar: "duz", ad: "Düz" }],
  satici_tipleri: [{ anahtar: "galeri", ad: "Galeri" }], kasalar: ["Sedan"], renkler: ["Beyaz"],
  iller: [{ anahtar: "ankara", ad: "Ankara" }], markalar: [{ anahtar: "renault", ad: "Renault" }], modeller: {},
};

let fetchSahte: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchSahte = vi.fn(async (yol: string, i?: RequestInit) => {
    const j = (v: unknown, durum = 200) => new Response(JSON.stringify(v), { status: durum, headers: { "Content-Type": "application/json" } });
    if (yol === "/api/meta") return j(meta);
    if (yol === "/api/taramalar/ayarlar") return j({
      siteler: { arabam: true, sahibinden: false }, sayfa_bekleme: [20, 40], detay_bekleme: [15, 30], en_az_aralik_saat: 3,
      gunluk_sayfa: 40, gunluk_detay: 200, sessiz_baslangic: "00:00", sessiz_bitis: "07:00", kullanici_bekleme_dk: 30,
    });
    if (yol === "/api/aramalar/onizleme") return j({ arabam_linkleri: ["https://www.arabam.com/ikinci-el/otomobil"], yerel_filtreler: [] });
    if (yol === "/api/aramalar") return j({ id: 9 }, 201);
    if (yol === "/api/aramalar/serbest") return j({
      filtreler: { ...bosFiltreler(), yakitlar: ["dizel"] }, cevrilemeyen: [], kaynak: "kural",
      hasar_onerisi: { parcalar: { kaput: "degisen" }, tramer_ust: 20000 },
      hasar_aciklamalari: ["Kaput: değişen olmasın", "Tramer en fazla 20.000 TL"],
    });
    if (yol === "/api/hasar-tercihi") return j(i?.method === "PUT" ? JSON.parse(String(i.body)) : {
      parcalar: { tavan: "boya" }, en_cok_degisen: 1, en_cok_boyali: null, tramer_ust: 50000, agir_hasar: true, eylem: "gizle",
    });
    return j([]);
  });
  vi.stubGlobal("fetch", fetchSahte);
});
afterEach(() => vi.unstubAllGlobals());

const ciz = () => render(<QueryClientProvider client={yeniSorguIstemcisi()}><AramaFormu /></QueryClientProvider>);
/** Kapalı bölümü açar. */
const ac = async (ad: RegExp) => userEvent.click(await screen.findByRole("button", { name: ad }));

describe("AramaFormu", () => {
  it("otomatik kapalıyken program gizli, hatırlatma saatleri görünür", async () => {
    ciz();
    expect(await screen.findByLabelText("Hatırlatma saatleri")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Program satırı ekle" })).not.toBeInTheDocument();
  });

  it("otomatik açılınca program satırı eklenir ve kaydedilir", async () => {
    ciz();
    await userEvent.type(await screen.findByLabelText("Ad"), "LPG Clio");
    await ac(/Tarama ayarları/);
    await userEvent.click(screen.getByRole("checkbox", { name: /programa göre otomatik tara/ }));
    expect(screen.queryByLabelText("Hatırlatma saatleri")).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Program satırı ekle" }));
    await userEvent.click(screen.getAllByRole("button", { name: "Kaydet" })[0]);
    const post = fetchSahte.mock.calls.find(([y, i]) => y === "/api/aramalar" && i?.method === "POST");
    const govde = JSON.parse(String(post?.[1]?.body));
    expect(govde.ad).toBe("LPG Clio");
    expect(govde.otomatik).toBe(true);
    expect(govde.program).toEqual([{ gunler: [0, 1, 2, 3, 4, 5, 6], saat: "09:00", mod: "hizli", siteler: ["arabam"] }]);
    expect(push).toHaveBeenCalledWith("/aramalar");
  });

  it("aramaya özel tarama ayarları: boş alanlar genel ayarı kullanır, doldurulanlar kaydedilir", async () => {
    ciz();
    await userEvent.type(await screen.findByLabelText("Ad"), "Özel");
    await ac(/Tarama ayarları/);
    const sinir = screen.getByLabelText("Site başına günlük sayfa sınırı");
    expect(await screen.findByText("Boş: genel ayar (40).")).toBeInTheDocument();
    expect(screen.getByText("Tümü Ayarlar'daki genel değerleri kullanıyor.")).toBeInTheDocument();
    await userEvent.type(sinir, "80");
    await userEvent.selectOptions(screen.getByLabelText("sahibinden.com taransın mı"), "evet");
    await userEvent.type(screen.getByLabelText("Sayfalar arası bekleme en az"), "5");
    expect(screen.getByText(/İkisini de doldurun/)).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Sayfalar arası bekleme en çok"), "9");
    expect(screen.getByText("3 ayar bu aramaya özel; boş alanlarda genel ayar geçerli.")).toBeInTheDocument();
    await userEvent.click(screen.getAllByRole("button", { name: "Kaydet" })[0]);
    const post = fetchSahte.mock.calls.find(([y, i]) => y === "/api/aramalar" && i?.method === "POST");
    expect(JSON.parse(String(post?.[1]?.body)).tarama_ayarlari.ozel).toEqual({
      siteler: { sahibinden: true }, sayfa_bekleme: [5, 9], detay_bekleme: null, en_az_aralik_saat: null, gunluk_sayfa: 80,
      gunluk_detay: null, sessiz_baslangic: null, sessiz_bitis: null, kullanici_bekleme_dk: null,
    });
  });

  it("genel ayarlara dön özel ayarları temizler", async () => {
    ciz();
    await ac(/Tarama ayarları/);
    const sinir = await screen.findByLabelText("Site başına günlük ilan detayı sınırı");
    await userEvent.type(sinir, "10");
    await userEvent.click(screen.getByRole("button", { name: "Genel ayarlara dön" }));
    expect(sinir).toHaveValue(null);
    expect(screen.getByText("Tümü Ayarlar'daki genel değerleri kullanıyor.")).toBeInTheDocument();
  });

  it("en çok detay sayfa × 50; sayfa değişince güncellenir, elle düşürülebilir ama aşılamaz", async () => {
    ciz();
    await userEvent.type(await screen.findByLabelText("Ad"), "Detay");
    await ac(/Tarama ayarları/);
    const sayfa = screen.getByLabelText("Site başına en çok sayfa");
    const detay = screen.getByLabelText("Detaylı modda en çok ilan");
    expect(detay).toHaveValue(150);
    expect(screen.getByText("3 sayfa × 50 ilan = 150")).toBeInTheDocument();
    await userEvent.clear(sayfa);
    await userEvent.type(sayfa, "5");
    expect(detay).toHaveValue(250);
    expect(detay).toHaveAttribute("max", "250");
    await userEvent.clear(detay);
    await userEvent.type(detay, "40");
    expect(detay).toHaveValue(40);
    await userEvent.clear(detay);
    await userEvent.type(detay, "900");
    expect(detay).toHaveValue(250);
    await userEvent.click(screen.getAllByRole("button", { name: "Kaydet" })[0]);
    const post = fetchSahte.mock.calls.find(([y, i]) => y === "/api/aramalar" && i?.method === "POST");
    const ta = JSON.parse(String(post?.[1]?.body)).tarama_ayarlari;
    expect([ta.azami_sayfa, ta.azami_detay]).toEqual([5, 250]);
  });

  it("arabam.com önizleme linki gösterilir", async () => {
    ciz();
    expect(await screen.findByText("https://www.arabam.com/ikinci-el/otomobil")).toBeInTheDocument();
  });

  it("cümledeki hasar isteklerini gösterir ve hasar tercihlerine ekler", async () => {
    ciz();
    await userEvent.type(await screen.findByLabelText("Aradığınız araç"), "dizel, kaput değişen olmasın, tramer 20 bin altı");
    await userEvent.click(screen.getByRole("button", { name: "Filtrelere çevir" }));
    expect(await screen.findByText(/Kaput: değişen olmasın, Tramer en fazla 20\.000 TL/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Hasar tercihlerine ekle" }));
    expect(await screen.findByText(/Hasar tercihleri güncellendi/)).toBeInTheDocument();
    const put = fetchSahte.mock.calls.find(([y, i]) => y === "/api/hasar-tercihi" && i?.method === "PUT");
    expect(JSON.parse(String(put?.[1]?.body))).toEqual({
      parcalar: { tavan: "boya", kaput: "degisen" }, en_cok_degisen: 1, en_cok_boyali: null, tramer_ust: 20000,
      agir_hasar: true, eylem: "gizle",
    });
  });

  it("ilk açılışta yalnız Temel açık; kapalı başlıklarda seçim özeti", async () => {
    ciz();
    const temel = await screen.findByRole("button", { name: /Temel/ });
    expect(temel).toHaveAttribute("aria-expanded", "true");
    for (const ad of [/Marka ve model/, /Fiyat, yıl ve km/, /Özellikler/, /Tarama ayarları/]) {
      expect(screen.getByRole("button", { name: ad })).toHaveAttribute("aria-expanded", "false");
    }
    expect(screen.getByRole("button", { name: /Marka ve model/ })).toHaveTextContent("Tüm markalar");
    expect(screen.getByRole("button", { name: /Fiyat, yıl ve km/ })).toHaveTextContent("Sınır yok");
    expect(screen.getByRole("button", { name: /Tarama ayarları/ })).toHaveTextContent("Elle; hatırlatma 09:00, 20:00 · 3 sayfa, en çok 150 detay");
    await ac(/Fiyat, yıl ve km/);
    await userEvent.type(screen.getByLabelText("Fiyat (₺) en çok"), "500000");
    await userEvent.type(screen.getByLabelText("Yıl en az"), "2015");
    await ac(/Fiyat, yıl ve km/);
    expect(screen.getByRole("button", { name: /Fiyat, yıl ve km/ })).toHaveTextContent("en çok 500.000 ₺ · en az 2015");
  });

  it("hatalı alanın bölümü kendiliğinden açılır, hata yazılır ve gönderilmez", async () => {
    ciz();
    await ac(/Fiyat, yıl ve km/);
    await userEvent.type(screen.getByLabelText("Yıl en az"), "2020");
    await userEvent.type(screen.getByLabelText("Yıl en çok"), "2010");
    await ac(/Fiyat, yıl ve km/);
    await ac(/Temel/);  // Temel'i kapat: ad hatası onu yeniden açmalı
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    expect(screen.getByRole("button", { name: /Temel/ })).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("button", { name: /Fiyat, yıl ve km/ })).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("Aramaya bir ad verin.")).toBeInTheDocument();
    expect(screen.getByText("Yıl: en az, en çoktan büyük olamaz.")).toBeInTheDocument();
    expect(screen.getByText("2 alanda düzeltme gerekiyor")).toBeInTheDocument();
    expect(fetchSahte.mock.calls.some(([y, i]) => y === "/api/aramalar" && i?.method === "POST")).toBe(false);
    // düzeltince hata kalkar
    await userEvent.type(screen.getByLabelText("Ad"), "Düzgün");
    expect(screen.queryByText("Aramaya bir ad verin.")).not.toBeInTheDocument();
  });

  it("geçersiz hatırlatma saati Tarama ayarlarını açar", async () => {
    ciz();
    await userEvent.type(await screen.findByLabelText("Ad"), "Saat");
    await ac(/Tarama ayarları/);
    const saat = screen.getByLabelText("Hatırlatma saatleri");
    await userEvent.clear(saat);
    await userEvent.type(saat, "9, 25:00");
    await ac(/Tarama ayarları/);
    expect(screen.getByRole("button", { name: /Tarama ayarları/ })).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    expect(screen.getByRole("button", { name: /Tarama ayarları/ })).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("Geçersiz saat: 9, 25:00 (SS:DD, ör. 09:00).")).toBeVisible();
  });

  it("sunucunun 422 hatası alanına ve bölümüne yerleşir", async () => {
    const eski = fetchSahte.getMockImplementation() as (y: string, i?: RequestInit) => Promise<Response>;
    fetchSahte.mockImplementation(async (yol: string, i?: RequestInit) => {
      if (yol === "/api/aramalar" && i?.method === "POST") {
        return new Response(JSON.stringify({ detail: [{ type: "value_error", loc: ["body", "filtreler", "km_max"],
          msg: "Value error, km çok büyük" }] }), { status: 422, headers: { "Content-Type": "application/json" } });
      }
      return eski(yol, i);
    });
    ciz();
    await userEvent.type(await screen.findByLabelText("Ad"), "Sunucu");
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    expect(await screen.findByText("km çok büyük")).toBeVisible();
    expect(screen.getByRole("button", { name: /Fiyat, yıl ve km/ })).toHaveAttribute("aria-expanded", "true");
    expect(push).not.toHaveBeenCalledWith("/aramalar");
  });

  it("kaydedilmemiş değişiklik belli olur ve sayfadan çıkarken uyarır", async () => {
    ciz();
    await screen.findByLabelText("Ad");
    expect(screen.getByRole("status")).toHaveTextContent("Yeni arama");
    const olay = () => { const e = new Event("beforeunload", { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; };
    expect(olay()).toBe(false);
    await userEvent.type(screen.getByLabelText("Ad"), "x");
    expect(screen.getByRole("status")).toHaveTextContent("Kaydedilmemiş değişiklikler");
    expect(olay()).toBe(true);
    await userEvent.clear(screen.getByLabelText("Ad"));
    expect(screen.getByRole("status")).toHaveTextContent("Yeni arama");
  });
});
