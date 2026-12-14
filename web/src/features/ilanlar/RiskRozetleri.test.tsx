import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { RiskRozetleri } from "./components/RiskRozetleri";

describe("risk rozetleri", () => {
  it("rozet ve açıklama (üzerine gelince ve ekran okuyucuda)", () => {
    render(<RiskRozetleri rozetler={[
      { tur: "kullanim", metin: "Taksi çıkması", ton: "kotu", aciklama: "taksiden çıkma" },
      { tur: "belge", metin: "Belgeden okundu", ton: "iyi", aciklama: null },
    ]} />);
    const liste = screen.getByRole("list", { name: "Risk bilgileri" });
    expect(liste.children).toHaveLength(2);
    expect(screen.getByText("Taksi çıkması").closest("li")).toHaveAttribute("title", "taksiden çıkma");
    expect(screen.getByText(": taksiden çıkma")).toHaveClass("sr-only");
  });

  it("rozet yoksa hiçbir şey çizilmez", () => {
    const { container } = render(<RiskRozetleri rozetler={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});
