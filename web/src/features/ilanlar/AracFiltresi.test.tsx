import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AracFiltresiCipi } from "./components/IlanlarEkrani";
import { VARSAYILAN_FILTRE } from "./filtre";

describe("araç filtresi çipi", () => {
  it("filtre yoksa görünmez", () => {
    const { container } = render(<AracFiltresiCipi filtre={VARSAYILAN_FILTRE} ad={null} temizle={() => {}} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("marka, model ve yılı gösterir; × model ve yılı temizler", () => {
    const temizle = vi.fn();
    render(<AracFiltresiCipi filtre={{ ...VARSAYILAN_FILTRE, marka_anahtar: "renault", model_anahtar: "clio", yil: 2010 }}
                             ad="Renault Clio" temizle={temizle} />);
    expect(screen.getByText("Renault Clio · 2010")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /filtreyi kaldır/i }));
    expect(temizle).toHaveBeenCalledOnce();
  });

  it("yalnız marka seçiliyse görünmez (marka sekmeyle seçilir)", () => {
    const { container } = render(<AracFiltresiCipi filtre={{ ...VARSAYILAN_FILTRE, marka_anahtar: "renault" }} ad={null}
                                                   temizle={() => {}} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("ad bilinmiyorsa anahtarları gösterir", () => {
    render(<AracFiltresiCipi filtre={{ ...VARSAYILAN_FILTRE, marka_anahtar: "renault", model_anahtar: "clio" }}
                             ad={null} temizle={() => {}} />);
    expect(screen.getByText("renault clio")).toBeInTheDocument();
  });
});
