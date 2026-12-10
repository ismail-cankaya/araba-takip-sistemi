import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { KayitListesi, kayitMetni } from "./components/KayitListesi";
import type { Yakalama } from "./types";

const k: Yakalama = {
  id: 1, arama_id: 2, arama_adi: "Clio", kaynak: "arabam", sayfa_url: "https://www.arabam.com/x", sayfa_no: 1, site_toplam: 400,
  okunan: 50, yeni: 7, fiyat_degisen: 2, filtre_disi: 3, atlanan: 0, durum: "tamam", hata_mesaji: null, zaman: "2026-12-10T06:00:00Z",
};

describe("KayitListesi", () => {
  it("satır özeti", () => expect(kayitMetni(k)).toBe("50 ilan okundu, 7 yeni, 2 fiyat değişti"));
  it("listede özet ve hata gösterilir", () => {
    render(<KayitListesi kayitlar={[k, { ...k, id: 2, durum: "hata", hata_mesaji: "Sayfa tanınmadı" }]} />);
    expect(screen.getAllByText("50 ilan okundu, 7 yeni, 2 fiyat değişti").length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Sayfa tanınmadı/).length).toBeGreaterThan(0);
  });
});
