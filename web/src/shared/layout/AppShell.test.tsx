import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AppShell } from "./AppShell";

vi.mock("next/navigation", () => ({ usePathname: () => "/ilanlar/5" }));

describe("AppShell", () => {
  it("Diğer düğmesi alt sayfayı açar", async () => {
    render(<AppShell><p>içerik</p></AppShell>);
    expect(screen.getByText("içerik")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Diğer" }));
    const sayfa = screen.getByRole("dialog", { name: "Diğer" });
    expect(within(sayfa).getByRole("link", { name: /Piyasa/ })).toHaveAttribute("href", "/piyasa");
    expect(within(sayfa).getByRole("link", { name: /Marka Rehberi/ })).toHaveAttribute("href", "/rehber");
    expect(within(sayfa).getByRole("link", { name: /Ayarlar/ })).toHaveAttribute("href", "/ayarlar");
  });

  it("etkin bağlantı aria-current taşır", () => {
    render(<AppShell durum={<span>tarama durumu</span>}><p>x</p></AppShell>);
    const aktifler = screen.getAllByRole("link", { current: "page" });
    expect(aktifler.length).toBeGreaterThan(0);
    aktifler.forEach((a) => expect(a).toHaveAttribute("href", "/ilanlar"));
    expect(screen.getByText("tarama durumu")).toBeInTheDocument();
  });
});
