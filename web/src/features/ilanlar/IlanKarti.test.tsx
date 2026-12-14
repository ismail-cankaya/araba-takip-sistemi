import { QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { yeniSorguIstemcisi } from "@/shared/api/sorgu";
import { ornekHasar } from "@/test/hasar";
import { HasarGizlenenNotu } from "./components/IlanlarEkrani";
import { IlanKarti } from "./components/IlanKarti";
import { IlanTablosu } from "./components/IlanTablosu";
import type { IlanOzet } from "./types";

export const ornekIlan = (d: Partial<IlanOzet> = {}): IlanOzet => ({
  id: 7, kaynak: "arabam", kaynak_ilan_no: "123", url: "https://www.arabam.com/ilan/x-123",
  model_adi: "Renault Clio 1.4 Extreme", marka: "Renault", model: "Clio", seri: null, yil: 2008, km: 201000,
  yakit: "benzin_lpg", vites: "duz", renk: "Gri", son_fiyat: 458000, ilk_fiyat: 487000, onceki_fiyat: 487000,
  dusus_yuzde: null, il: "Mersin", ilce: null, satici_tipi: null, resim_url: null, ilan_tarihi: null,
  ilk_gorulme: "2026-12-09T08:00:00Z", son_gorulme: "2026-12-10T08:00:00Z", gun: 1, yeni: false, takip: false,
  ilgilenmiyorum: false, adil_deger: null, sapma_yuzde: null, arac_ilan_sayisi: 1, ilgilenmeme_nedeni: null,
  satildi: false, kisisel_puan: null, uymayan: [], hasar: null, hasar_ihlal: [], detay_eksik: false, ...d,
});

const sar = (c: ReactNode) => render(<QueryClientProvider client={yeniSorguIstemcisi()}>{c}</QueryClientProvider>);

describe("detay eksik işareti", () => {
  it("kartta rozet ve piyasa göstergesinde hasar notu", () => {
    sar(<IlanKarti ilan={ornekIlan({ detay_eksik: true, sapma_yuzde: -12, adil_deger: 520000 })} />);
    expect(screen.getByText("Detay eksik")).toBeInTheDocument();
    expect(screen.getByText(/hasar bilgisi yok/)).toBeInTheDocument();
  });

  it("detayı tam ilanda işaret yok", () => {
    sar(<IlanKarti ilan={ornekIlan({ sapma_yuzde: -12, adil_deger: 520000 })} />);
    expect(screen.queryByText("Detay eksik")).not.toBeInTheDocument();
    expect(screen.queryByText(/hasar bilgisi yok/)).not.toBeInTheDocument();
  });

  it("tabloda rozet", () => {
    sar(<IlanTablosu ilanlar={[ornekIlan({ detay_eksik: true })]} />);
    expect(screen.getByText("Detay eksik")).toBeInTheDocument();
  });
});

describe("IlanKarti", () => {
  it("düşüş yüzdesi ve üstü çizili eski fiyat", () => {
    sar(<IlanKarti ilan={ornekIlan({ dusus_yuzde: 6 })} />);
    expect(screen.getByText("−%6")).toBeInTheDocument();
    const eski = screen.getByText("487.000 ₺");
    expect(eski.tagName).toBe("S");
    expect(screen.getByText("458.000 ₺")).toBeInTheDocument();
  });

  it("yeni rozeti ve takip düğmesi durumu", () => {
    sar(<IlanKarti ilan={ornekIlan({ yeni: true, takip: true })} />);
    expect(screen.getByText("Yeni")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Takipten çıkar" })).toHaveAttribute("aria-pressed", "true");
  });

  it("takipte değilse aria-pressed false", () => {
    sar(<IlanKarti ilan={ornekIlan()} />);
    expect(screen.getByRole("button", { name: "Takip et" })).toHaveAttribute("aria-pressed", "false");
  });

  it("tercih uyumsuzluğu ve aynı araç", () => {
    sar(<IlanKarti ilan={ornekIlan({ uymayan: ["renk"], arac_ilan_sayisi: 3 })} />);
    expect(screen.getByText(/Tercihinize uymuyor/)).toHaveTextContent("renk");
    expect(screen.getByText("3 ilan, aynı araç")).toBeInTheDocument();
  });

  it("detay bağlantısı ve piyasa göstergesi", () => {
    sar(<IlanKarti ilan={ornekIlan({ sapma_yuzde: -11, adil_deger: 515000 })} />);
    expect(screen.getByRole("link", { name: /Renault Clio/ })).toHaveAttribute("href", "/ilanlar/7");
    expect(screen.getByText("Piyasanın %11 altında")).toBeInTheDocument();
  });
});

describe("hasar özeti listede", () => {
  const hasar = ornekHasar({ parcalar: { kaput: "degisen", tavan: "boyali" } });

  it("kartta hasar satırı ve kırmızı ihlal", () => {
    sar(<IlanKarti ilan={ornekIlan({ hasar, hasar_ihlal: ["kaput"] })} />);
    expect(screen.getByText("Kaput değişen")).toHaveClass("text-kirmizi");
    expect(screen.getByText("1 boyalı")).toBeInTheDocument();
  });

  it("kartta bilgi yoksa gri yazı", () => {
    sar(<IlanKarti ilan={ornekIlan()} />);
    expect(screen.getByText("Hasar bilgisi yok")).toBeInTheDocument();
  });

  it("tabloda hasar sütunu", () => {
    sar(<IlanTablosu ilanlar={[ornekIlan({ hasar, hasar_ihlal: [] })]} />);
    expect(screen.getByRole("columnheader", { name: "Hasar" })).toBeInTheDocument();
    expect(screen.getByText("1 değişen")).toBeInTheDocument();
  });

  it("gizlenen ilan notu ve göster düğmesi", () => {
    let gosterildi = false;
    render(<HasarGizlenenNotu sayi={3} goster={() => { gosterildi = true; }} />);
    expect(screen.getByText(/3 ilan hasar tercihiniz nedeniyle gizlendi/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Göster" }));
    expect(gosterildi).toBe(true);
  });

  it("gizlenen yoksa not yok", () => {
    const { container } = render(<HasarGizlenenNotu sayi={0} goster={() => {}} />);
    expect(container).toBeEmptyDOMElement();
  });
});
