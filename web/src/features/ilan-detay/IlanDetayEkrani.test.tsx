import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { IlanDetayEkrani } from "./components/IlanDetayEkrani";

vi.mock("next/navigation", () => ({ useRouter: () => ({ back: vi.fn(), push: vi.fn() }), usePathname: () => "/ilanlar/5" }));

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
let aktifDetay: unknown = detay;
beforeEach(() => {
  aktifDetay = detay;
  fetchSahte = vi.fn(async (yol: string, init?: RequestInit) => {
    const govde = (v: unknown) => new Response(JSON.stringify(v), { status: 200, headers: { "Content-Type": "application/json" } });
    if (yol.includes("/maliyet")) return govde(maliyet);
    if (yol.includes("/sorular")) return govde({ kural: ["Tramer kaydı var mı?"], ai: null, ai_kullanilabilir: false });
    if (yol.includes("/raporlar")) return govde([]);
    if (yol.includes("/fotograflar/analiz")) return govde({ durum: "basladi" });
    if (yol.includes("/pazarlik")) return govde({ indirim_yuzde: 5, acilis: 600000, hedef: 610000, vazgecme: 630000, gerekceler: [] });
    if (init?.method === "PATCH") return govde({ ...detay, ...JSON.parse(String(init.body)) });
    return govde(aktifDetay);
  });
  vi.stubGlobal("fetch", fetchSahte);
});
afterEach(() => vi.unstubAllGlobals());

const ciz = () => render(<QueryClientProvider client={yeniSorguIstemcisi()}><IlanDetayEkrani id={5} /></QueryClientProvider>);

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

  it("açıklamanın yapay zekâ özetini, alıntılı bulgularını ve orijinal metnini gösterir", async () => {
    const ham = "Araç bilgileri\n2019'a kadar taksi olarak kullanıldı.\nHASAR KAYDI 45000 TL VARDIR";
    aktifDetay = { ...detay, aciklama: {
      durum: "tamam", kaynak: "ollama:qwen2.5:7b", hata: null, zaman: "2026-12-10T08:00:00Z",
      alanlar: { hasar_kaydi: true, tramer_tutari: 45000, agir_hasar: null, boyali_parcalar: null,
                 lokal_boyali_parcalar: null, degisen_parcalar: null, ekspertiz_var: null, takas: null, acil: null,
                 pazarlik: null, sinyaller: [] },
      bulgular: [
        { tur: "kullanim", deger: "taksi", alinti: "2019'a kadar taksi olarak kullanıldı", yontem: "kural", guven: "yuksek", ton: "dikkat" },
        { tur: "tramer", deger: 45000, alinti: "HASAR KAYDI 45000 TL VARDIR", yontem: "kural", guven: "yuksek", ton: "dikkat" },
      ],
      ozet: "Araç 2019'a kadar taksiydi; 45.000 TL tramer kaydı var.", ozet_kaynak: "ollama:qwen2.5:7b",
      ham_metin: ham, surum_sayisi: 2,
    } };
    ciz();
    expect(await screen.findByText("Araç 2019'a kadar taksiydi; 45.000 TL tramer kaydı var.")).toBeInTheDocument();
    expect(screen.getByText("Taksi olarak kullanılmış")).toBeInTheDocument();
    expect(screen.getByText("2019'a kadar taksi olarak kullanıldı")).toBeInTheDocument();
    expect(screen.getByText("Tramer 45.000 ₺")).toBeInTheDocument();
    expect(screen.getByText("Orijinal açıklamayı göster")).toBeInTheDocument();
    expect(screen.getByText((_, el) => el?.tagName === "P" && el.textContent === ham)).toBeInTheDocument();
    expect(screen.getByText(/2 farklı hali görüldü/)).toBeInTheDocument();
  });

  it("fotoğraflardan okunan ekspertiz ve tramer bilgisini gösterir, analizi başlatır", async () => {
    aktifDetay = { ...detay, fotograflar: {
      toplam: 12, analiz_edilen: 10, bekleyen: 2, hatali: 0, calisiyor: false, model: "qwen3-vl:8b-instruct",
      zaman: "2026-12-10T08:00:00Z", siniflar: { dis: 8, ekspertiz_raporu: 1, tramer_ekrani: 1 },
      ekspertiz: [{ url: "https://cdn/1.jpg", sira: 3, aktif: true, zaman: null,
                    okuma: { okunabilir: true, parcalar: { kaput: "boyali", tavan: "degisen", bagaj: "orijinal",
                                                           on_tampon: "orijinal" } } }],
      tramer: [{ url: "https://cdn/2.jpg", sira: 4, aktif: false, zaman: null,
                 okuma: { okunabilir: true, hasar_kaydi_yok: false, toplam: 1203.89,
                          kayitlar: [{ tarih: "2021-03-12", tutar: 650.68 }, { tarih: null, tutar: 553.21 }] } }],
    } };
    ciz();
    expect(await screen.findByText("Kaput: boyalı")).toBeInTheDocument();
    expect(screen.getByText("Tavan: değişen")).toBeInTheDocument();
    expect(screen.getByText("9 parça okunamadı.")).toBeInTheDocument();
    expect(screen.getByText("12.03.2021: 650,68 ₺")).toBeInTheDocument();
    expect(screen.getByText("Toplam 1.203,89 ₺")).toBeInTheDocument();
    expect(screen.getByText("5. fotoğraf (ilandan kaldırılmış)")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Kalanları analiz et" }));
    expect(fetchSahte.mock.calls.some(([yol, init]) =>
      String(yol).includes("/fotograflar/analiz") && init?.method === "POST")).toBe(true);
  });

  it("fotoğraf listesi yoksa açıklar", async () => {
    ciz();
    expect(await screen.findByText(/Fotoğraf listesi yok/)).toBeInTheDocument();
  });

  it("risk profili: kaynak, güven, alıntı ve çelişkiler", async () => {
    const bos = { durum: "orijinal", kaynaklar: { site: "orijinal" }, dayanak: "site", guven: "yuksek", celiski: null };
    const parcalar = Object.fromEntries(["on_tampon", "tavan", "bagaj", "arka_tampon", "sol_on_camurluk", "sol_on_kapi",
      "sol_arka_kapi", "sol_arka_camurluk", "sag_on_camurluk", "sag_on_kapi", "sag_arka_kapi", "sag_arka_camurluk"].map((p) => [p, bos]));
    aktifDetay = { ...detay, risk_rozetleri: [{ tur: "kullanim", metin: "Taksi çıkması", ton: "kotu", aciklama: "taksiden çıkma" }],
      risk: {
        surum: 2, sinif: "degisenli", bilinen_parca: 13, belirsiz_hasar: [], diger: [], belirsiz: [],
        parcalar: { ...parcalar, kaput: { durum: "degisen", kaynaklar: { ekspertiz: "degisen", site: "orijinal" },
                                          dayanak: "ekspertiz", guven: "yuksek", celiski: "ekspertiz görseli: değişen, site: orijinal" } },
        tramer: { tutar: 1203.89, kaynaklar: { tramer_gorseli: 1203.89 }, dayanak: "tramer_gorseli", guven: "yuksek", celiski: null },
        agir_hasar: { deger: false, kaynaklar: { site: false } },
        kullanim: { deger: "taksi", alinti: "taksiden çıkma", kaynak: "aciklama", guven: "orta" },
        notlar: [{ tur: "airbag", deger: "acmis", alinti: "airbag açmış", ton: "kotu" }],
        celiskiler: ["Kaput: ekspertiz görseli: değişen, site: orijinal"], kaynaklar: ["ekspertiz", "tramer_gorseli", "site"],
      } };
    ciz();
    const bolum = (await screen.findByRole("heading", { name: "Risk profili" })).closest("section")!;
    const b = within(bolum);
    expect(b.getByText("Değişenli")).toBeInTheDocument();
    expect(b.getByText("Kaput: değişen")).toBeInTheDocument();
    expect(b.getByText(/ekspertiz görseli, güven yüksek/)).toBeInTheDocument();
    expect(b.getByText("1.204 ₺")).toBeInTheDocument();
    expect(b.getByText("taksiden çıkma")).toBeInTheDocument();
    expect(b.getByText("airbag açmış")).toBeInTheDocument();
    expect(b.getByText("Kaput: ekspertiz görseli: değişen, site: orijinal")).toBeInTheDocument();
    expect(b.getByText(/Kaynaklar: ekspertiz görseli, tramer görseli, site/)).toBeInTheDocument();
  });

  it("risk profili yoksa bölüm çıkmaz", async () => {
    ciz();
    await screen.findByRole("heading", { level: 1 });
    expect(screen.queryByRole("heading", { name: "Risk profili" })).not.toBeInTheDocument();
  });
});
