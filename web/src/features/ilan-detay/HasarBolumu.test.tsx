import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ornekHasar } from "@/test/hasar";
import { HasarBolumu } from "./components/HasarBolumu";

describe("HasarBolumu", () => {
  it("13 parça, durumlar, çelişki ve kaynak", () => {
    render(<HasarBolumu hasar={ornekHasar({
      parcalar: { kaput: "degisen", tavan: "boyali", bagaj: "lokal", on_tampon: "orijinal" },
      cakismalar: ["Sitede değişen: Tavan; açıklamada geçmiyor"], kaynaklar: ["site", "aciklama"], tramer: 8000,
    })} ihlal={["kaput"]} />);
    const satirlar = screen.getAllByRole("listitem").filter((l) => l.hasAttribute("data-parca"));
    expect(satirlar).toHaveLength(13);
    expect(screen.getByText("Kaput").closest("li")).toHaveTextContent("değişen");
    expect(screen.getByText("Kaput").closest("li")).toHaveClass("text-kirmizi");
    expect(screen.getByText("Tavan").closest("li")).toHaveTextContent("boyalı");
    expect(screen.getByText("Bagaj").closest("li")).toHaveTextContent("lokal boyalı");
    expect(screen.getByText("Ön tampon").closest("li")).toHaveTextContent("orijinal");
    expect(screen.getByText("Sol ön kapı").closest("li")).toHaveTextContent("belirtilmemiş");
    expect(screen.getByText("Sitede değişen: Tavan; açıklamada geçmiyor")).toBeInTheDocument();
    expect(screen.getByText(/Kaynak: site \+ açıklama/)).toBeInTheDocument();
    expect(screen.getByText(/Tramer: 8 bin TL/)).toBeInTheDocument();
  });

  it("bilgi yoksa açıklayıcı metin", () => {
    render(<HasarBolumu hasar={null} ihlal={[]} />);
    expect(screen.getByText(/Boya\/değişen bilgisi henüz yok/)).toBeInTheDocument();
  });
});
