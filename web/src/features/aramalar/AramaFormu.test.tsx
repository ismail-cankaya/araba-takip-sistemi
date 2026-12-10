import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { AramaFormu } from "./components/AramaFormu";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push, back: vi.fn(), refresh: vi.fn() }) }));

const meta = {
  yakitlar: [{ anahtar: "benzin_lpg", ad: "Benzin+LPG" }], vitesler: [{ anahtar: "duz", ad: "Düz" }],
  satici_tipleri: [{ anahtar: "galeri", ad: "Galeri" }], kasalar: ["Sedan"], renkler: ["Beyaz"],
  iller: [{ anahtar: "ankara", ad: "Ankara" }], markalar: [{ anahtar: "renault", ad: "Renault" }], modeller: {},
};

let fetchSahte: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchSahte = vi.fn(async (yol: string) => {
    const j = (v: unknown, durum = 200) => new Response(JSON.stringify(v), { status: durum, headers: { "Content-Type": "application/json" } });
    if (yol === "/api/meta") return j(meta);
    if (yol === "/api/aramalar/onizleme") return j({ arabam_linkleri: ["https://www.arabam.com/ikinci-el/otomobil"], yerel_filtreler: [] });
    if (yol === "/api/aramalar") return j({ id: 9 }, 201);
    return j([]);
  });
  vi.stubGlobal("fetch", fetchSahte);
});
afterEach(() => vi.unstubAllGlobals());

const ciz = () => render(<QueryClientProvider client={yeniSorguIstemcisi()}><AramaFormu /></QueryClientProvider>);

describe("AramaFormu", () => {
  it("otomatik kapalıyken program gizli, hatırlatma saatleri görünür", async () => {
    ciz();
    expect(await screen.findByLabelText("Hatırlatma saatleri")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Program satırı ekle" })).not.toBeInTheDocument();
  });

  it("otomatik açılınca program satırı eklenir ve kaydedilir", async () => {
    ciz();
    await userEvent.type(await screen.findByLabelText("Ad"), "LPG Clio");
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

  it("arabam.com önizleme linki gösterilir", async () => {
    ciz();
    expect(await screen.findByText("https://www.arabam.com/ikinci-el/otomobil")).toBeInTheDocument();
  });
});
