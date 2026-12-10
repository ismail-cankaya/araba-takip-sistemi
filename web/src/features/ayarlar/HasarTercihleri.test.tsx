import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { HasarTercihleri } from "./components/HasarTercihleri";

const VARSAYILAN = { parcalar: {}, en_cok_degisen: null, en_cok_boyali: null, tramer_ust: null, agir_hasar: false, eylem: "isaretle" };

let f: ReturnType<typeof vi.fn>;
beforeEach(() => {
  f = vi.fn(async (_y: string, i?: RequestInit) => new Response(i?.method === "PUT" ? String(i.body) : JSON.stringify(VARSAYILAN),
    { status: 200, headers: { "Content-Type": "application/json" } }));
  vi.stubGlobal("fetch", f);
});
afterEach(() => vi.unstubAllGlobals());

describe("HasarTercihleri", () => {
  it("13 parça üç seçenekle", async () => {
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><HasarTercihleri /></QueryClientProvider>);
    const kaput = await screen.findByRole("combobox", { name: "Kaput" });
    expect(within(kaput).getAllByRole("option").map((o) => o.textContent)).toEqual(["Fark etmez", "Değişen olmasın", "Boya da olmasın"]);
    expect(screen.getAllByRole("combobox").filter((s) => s.getAttribute("data-parca"))).toHaveLength(13);
  });

  it("seçimleri PUT ile kaydeder ve ilan/panel sorgularını yeniler", async () => {
    const istemci = yeniSorguIstemcisi();
    const gecersiz = vi.spyOn(istemci, "invalidateQueries");
    render(<QueryClientProvider client={istemci}><HasarTercihleri /></QueryClientProvider>);
    await userEvent.selectOptions(await screen.findByRole("combobox", { name: "Kaput" }), "degisen");
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Tavan" }), "boya");
    await userEvent.type(screen.getByLabelText("Tramer üst sınırı (TL)"), "20000");
    await userEvent.click(screen.getByRole("checkbox", { name: "Ağır hasar kayıtlı olmasın" }));
    await userEvent.click(screen.getByRole("radio", { name: "Listeden gizle" }));
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    const put = f.mock.calls.find(([, i]) => i?.method === "PUT");
    expect(put?.[0]).toBe("/api/hasar-tercihi");
    expect(JSON.parse(String(put?.[1]?.body))).toEqual({
      ...VARSAYILAN, parcalar: { kaput: "degisen", tavan: "boya" }, tramer_ust: 20000, agir_hasar: true, eylem: "gizle",
    });
    expect(await screen.findByText("Kaydedildi.")).toBeInTheDocument();
    const anahtarlar = gecersiz.mock.calls.map(([a]) => JSON.stringify(a?.queryKey));
    expect(anahtarlar).toEqual(expect.arrayContaining(['["ilanlar"]', '["panel"]']));
  });

  it("boş sayı alanı null gönderir", async () => {
    f.mockImplementation(async (_y: string, i?: RequestInit) => new Response(
      i?.method === "PUT" ? String(i.body) : JSON.stringify({ ...VARSAYILAN, en_cok_boyali: 2 }),
      { status: 200, headers: { "Content-Type": "application/json" } }));
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><HasarTercihleri /></QueryClientProvider>);
    await userEvent.clear(await screen.findByLabelText("En çok boyalı parça"));
    await userEvent.click(screen.getByRole("button", { name: "Kaydet" }));
    const put = f.mock.calls.find(([, i]) => i?.method === "PUT");
    expect(JSON.parse(String(put?.[1]?.body)).en_cok_boyali).toBeNull();
  });
});
