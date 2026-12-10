import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Chip, EmptyState, IconButton, PiyasaGostergesi, Plaka, Sheet, Tabs } from "./index";
import { Star } from "lucide-react";
import Link from "next/link";

describe("Chip", () => {
  it("aria-pressed ve tıklama", async () => {
    const tik = vi.fn();
    render(<Chip aktif sayi={3} onClick={tik}>Yeni</Chip>);
    const d = screen.getByRole("button", { name: /Yeni/ });
    expect(d).toHaveAttribute("aria-pressed", "true");
    expect(d).toHaveTextContent("3");
    await userEvent.click(d);
    expect(tik).toHaveBeenCalledOnce();
  });
});

describe("Tabs", () => {
  const sekmeler = [{ anahtar: "ozet", ad: "Özet" }, { anahtar: "fiyat", ad: "Fiyat geçmişi" }, { anahtar: "maliyet", ad: "Maliyet" }];

  it("tık ve ok tuşu ile seçer", async () => {
    const sec = vi.fn();
    render(<Tabs sekmeler={sekmeler} secili="ozet" onSec={sec} />);
    expect(screen.getByRole("tablist")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Özet" })).toHaveAttribute("aria-selected", "true");
    await userEvent.click(screen.getByRole("tab", { name: "Fiyat geçmişi" }));
    expect(sec).toHaveBeenLastCalledWith("fiyat");
    fireEvent.keyDown(screen.getByRole("tab", { name: "Özet" }), { key: "ArrowRight" });
    expect(sec).toHaveBeenLastCalledWith("fiyat");
    fireEvent.keyDown(screen.getByRole("tab", { name: "Özet" }), { key: "ArrowLeft" });
    expect(sec).toHaveBeenLastCalledWith("maliyet");
  });
});

describe("Sheet", () => {
  it("Esc ile kapanır, kapalıyken içerik yok", () => {
    const kapat = vi.fn();
    const { rerender } = render(<Sheet acik baslik="Diğer" onKapat={kapat}><a href="/piyasa">Piyasa</a></Sheet>);
    expect(screen.getByRole("dialog", { name: "Diğer" })).toBeInTheDocument();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(kapat).toHaveBeenCalledOnce();
    rerender(<Sheet acik={false} baslik="Diğer" onKapat={kapat}><a href="/piyasa">Piyasa</a></Sheet>);
    expect(screen.queryByText("Piyasa")).not.toBeInTheDocument();
  });

  it("arka plan tıklaması kapatır", async () => {
    const kapat = vi.fn();
    render(<Sheet acik baslik="Filtreler" onKapat={kapat}>içerik</Sheet>);
    await userEvent.click(screen.getByTestId("sheet-arka"));
    expect(kapat).toHaveBeenCalled();
  });
});

describe("Plaka", () => {
  it("TR şeridi ve site adı", () => {
    render(<Plaka kaynak="arabam" />);
    expect(screen.getByText("TR")).toBeInTheDocument();
    expect(screen.getByText("arabam")).toBeInTheDocument();
  });
});

describe("PiyasaGostergesi", () => {
  it("sapma ile metin ve nokta konumu", () => {
    const { container } = render(<PiyasaGostergesi sapma={-11} adil={445000} />);
    expect(screen.getByText("Piyasanın %11 altında")).toBeInTheDocument();
    expect(screen.getByText("adil 445.000 ₺")).toBeInTheDocument();
    const nokta = container.querySelector("[data-nokta]") as HTMLElement;
    expect(nokta.style.left).toBe("22.5%");
  });

  it("değerleme yoksa örnek sayısı, nokta yok", () => {
    const { container } = render(<PiyasaGostergesi sapma={null} adil={null} orneklem={12} gereken={30} />);
    expect(screen.getByText("Piyasa değeri için 12/30 ilan")).toBeInTheDocument();
    expect(container.querySelector("[data-nokta]")).toBeNull();
  });

  it("değerleme ve örnek bilgisi yoksa hiçbir şey çizmez", () => {
    const { container } = render(<PiyasaGostergesi sapma={null} adil={null} />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("IconButton ve EmptyState", () => {
  it("erişilebilir ad", () => {
    render(<IconButton etiket="Takip et" aktif><Star /></IconButton>);
    expect(screen.getByRole("button", { name: "Takip et" })).toHaveAttribute("aria-pressed", "true");
  });

  it("boş durum başlık, açıklama, eylem", () => {
    render(<EmptyState baslik="İlan yok" aciklama="Bir arama ekleyin." eylem={<Link href="/aramalar">Arama ekle</Link>} />);
    expect(screen.getByText("İlan yok")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Arama ekle" })).toBeInTheDocument();
  });
});
