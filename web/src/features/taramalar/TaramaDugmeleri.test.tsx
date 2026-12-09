import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { TaramaDugmeleri } from "./components/TaramaDugmeleri";

afterEach(() => vi.unstubAllGlobals());

describe("TaramaDugmeleri", () => {
  it("409 zorla_gerekli → mesaj ve Yine de tara; ikinci basış zorla gönderir", async () => {
    const f = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "Son taramadan beri 2 saat geçmedi", zorla_gerekli: true }),
        { status: 409, headers: { "Content-Type": "application/json" } }))
      .mockResolvedValue(new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", f);
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><TaramaDugmeleri aramaId={4} siteler={["arabam"]} /></QueryClientProvider>);
    await userEvent.click(screen.getByRole("button", { name: "Hızlı tara" }));
    expect(await screen.findByText("Son taramadan beri 2 saat geçmedi")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Yine de tara" }));
    const ikinci = JSON.parse(String(f.mock.calls[1][1].body));
    expect(ikinci).toEqual({ arama_id: 4, mod: "hizli", siteler: ["arabam"], zorla: true });
    expect(await screen.findByText(/Sıraya eklendi/)).toBeInTheDocument();
  });

  it("site linki yoksa söyler", () => {
    render(<QueryClientProvider client={yeniSorguIstemcisi()}><TaramaDugmeleri aramaId={4} siteler={[]} /></QueryClientProvider>);
    expect(screen.getByText(/Taranacak site linki yok/)).toBeInTheDocument();
  });
});
