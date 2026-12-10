import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ornekHasar } from "@/test/hasar";
import { HasarSatiri } from "./HasarSatiri";

describe("HasarSatiri", () => {
  const h = ornekHasar({
    parcalar: { kaput: "degisen", tavan: "boyali", bagaj: "lokal", on_tampon: "orijinal" },
    diger: ["Tavan (Dolu Eziği)"], tramer: 8000, cakismalar: ["Sitede değişen: Tavan; açıklamada geçmiyor"],
    kaynaklar: ["site", "aciklama"],
  });

  it("özet satırı; ihlal kırmızı", () => {
    render(<HasarSatiri hasar={h} ihlal={["kaput"]} />);
    expect(screen.getByText("Kaput değişen")).toHaveClass("text-kirmizi");
    expect(screen.getByText("1 boyalı")).not.toHaveClass("text-kirmizi");
  });

  it("ayrıntı tıklayınca açılır", () => {
    render(<HasarSatiri hasar={h} ihlal={[]} />);
    const dugme = screen.getByRole("button", { name: /Hasar ayrıntısı/ });
    expect(dugme).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(dugme);
    expect(dugme).toHaveAttribute("aria-expanded", "true");
    const kutu = screen.getByRole("region", { name: "Hasar ayrıntısı" });
    expect(kutu).toHaveTextContent("Değişen: Kaput");
    expect(kutu).toHaveTextContent("Boyalı: Tavan");
    expect(kutu).toHaveTextContent("Lokal boyalı: Bagaj");
    expect(kutu).toHaveTextContent("Tavan (Dolu Eziği)");
    expect(kutu).toHaveTextContent("Tramer: 8 bin TL");
    expect(kutu).toHaveTextContent("Sitede değişen: Tavan; açıklamada geçmiyor");
    expect(kutu).toHaveTextContent("Kaynak: site + açıklama");
  });

  it("fare üstüne gelince açılır, ayrılınca kapanır", () => {
    render(<HasarSatiri hasar={h} ihlal={[]} />);
    const sarici = screen.getByRole("button", { name: /Hasar ayrıntısı/ }).parentElement!;
    fireEvent.mouseEnter(sarici);
    expect(screen.getByRole("region", { name: "Hasar ayrıntısı" })).toBeInTheDocument();
    fireEvent.mouseLeave(sarici);
    expect(screen.queryByRole("region", { name: "Hasar ayrıntısı" })).not.toBeInTheDocument();
  });

  it("bilgi yoksa düğme yok", () => {
    render(<HasarSatiri hasar={null} ihlal={[]} />);
    expect(screen.getByText("Hasar bilgisi yok")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("açıkken öne çıkar, sabit konumlu açılır ve kaydırınca kapanır", () => {
    render(<HasarSatiri hasar={h} ihlal={[]} />);
    const dugme = screen.getByRole("button", { name: /Hasar ayrıntısı/ });
    expect(dugme.parentElement).toHaveClass("z-10");
    fireEvent.click(dugme);
    expect(dugme.parentElement).toHaveClass("z-30");
    expect(screen.getByRole("region", { name: "Hasar ayrıntısı" })).toHaveStyle({ position: "fixed" });
    fireEvent.scroll(window);
    expect(screen.queryByRole("region", { name: "Hasar ayrıntısı" })).not.toBeInTheDocument();
  });

  it("çelişki satırda turuncu", () => {
    render(<HasarSatiri hasar={h} ihlal={[]} />);
    expect(screen.getByText("site ≠ açıklama")).toHaveClass("text-turuncu");
  });
});
