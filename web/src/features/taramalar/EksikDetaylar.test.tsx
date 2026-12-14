import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { EksikDetaylar } from "./components/EksikDetaylar";
import { MOD_ADLARI } from "./types";

afterEach(() => vi.unstubAllGlobals());

const j = (v: unknown, durum = 200) => new Response(JSON.stringify(v), { status: durum, headers: { "Content-Type": "application/json" } });
const ciz = () => render(<QueryClientProvider client={yeniSorguIstemcisi()}><EksikDetaylar /></QueryClientProvider>);

describe("Eksik detaylar", () => {
  it("arama ve site başına eksik sayısı; düğme yalnız o site için eksik işi başlatır", async () => {
    const f = vi.fn(async (yol: string, i?: RequestInit) => yol === "/api/taramalar/eksik" && i?.method !== "POST"
      ? j([{ arama_id: 4, arama_adi: "LPG", site: "arabam", adet: 37 }, { arama_id: 4, arama_adi: "LPG", site: "sahibinden", adet: 2 }])
      : j([]));
    vi.stubGlobal("fetch", f);
    ciz();
    const satir = await screen.findByRole("listitem", { name: /LPG · arabam\.com/ });
    expect(satir).toHaveTextContent("37 ilanın detayı eksik");
    await userEvent.click(within(satir).getByRole("button", { name: "Eksik detayları tara" }));
    const post = f.mock.calls.find(([y, i]) => y === "/api/taramalar" && i?.method === "POST");
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({ arama_id: 4, mod: "eksik", siteler: ["arabam"], zorla: false });
    expect(await within(satir).findByText(/Sıraya eklendi/)).toBeInTheDocument();
  });

  it("eksik yoksa bölüm görünmez", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => j([])));
    const { container } = ciz();
    await new Promise((r) => setTimeout(r, 20));
    expect(container).toBeEmptyDOMElement();
  });

  it("iş türü adı", () => expect(MOD_ADLARI.eksik).toBe("Eksik detay"));
});
