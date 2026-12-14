import { describe, expect, it } from "vitest";
import { apiSorgusu, filtreyiOku, filtreyiYaz, VARSAYILAN_FILTRE } from "./filtre";

describe("ilan filtresi URL'de", () => {
  it("geçersiz değer varsayılana düşer", () => {
    const f = filtreyiOku(new URLSearchParams("durum=dusen&siralama=xx&arama_id=abc&kaynak=ebay"));
    expect(f.durum).toBe("dusen");
    expect(f.siralama).toBe("yeni");
    expect(f.arama_id).toBeNull();
    expect(f.kaynak).toBeNull();
  });

  it("varsayılanlar yazılmaz", () => {
    expect(filtreyiYaz(VARSAYILAN_FILTRE)).toBe("");
  });

  it("gidiş-dönüş eşit", () => {
    const f = { ...VARSAYILAN_FILTRE, arama_id: 3, durum: "firsat" as const, sadece_takip: true, kaynak: "arabam",
      siralama: "km" as const, q: "clio izmir", ilgilenmiyorum_gizle: false, hasar_gizle: false,
      marka_anahtar: "renault", model_anahtar: "clio", yil: 2012 };
    expect(filtreyiOku(new URLSearchParams(filtreyiYaz(f)))).toEqual(f);
  });

  it("marka, model ve yıl okunur; geçersiz yıl düşer", () => {
    const f = filtreyiOku(new URLSearchParams("marka=renault&model=clio&yil=2010"));
    expect([f.marka_anahtar, f.model_anahtar, f.yil]).toEqual(["renault", "clio", 2010]);
    expect(filtreyiYaz(f)).toBe("marka=renault&model=clio&yil=2010");
    // eski bağlantılar
    expect(filtreyiOku(new URLSearchParams("marka_anahtar=fiat&model_anahtar=egea")))
      .toMatchObject({ marka_anahtar: "fiat", model_anahtar: "egea" });
    expect(filtreyiOku(new URLSearchParams("yil=abc")).yil).toBeNull();
    expect(filtreyiOku(new URLSearchParams("")).marka_anahtar).toBeNull();
  });

  it("API sorgusu sayfa ve adet içerir", () => {
    const s = new URLSearchParams(apiSorgusu({ ...VARSAYILAN_FILTRE, q: " egea " }, 2, 30));
    expect(s.get("sayfa")).toBe("2");
    expect(s.get("adet")).toBe("30");
    expect(s.get("q")).toBe("egea");
    expect(s.get("ilgilenmiyorum_gizle")).toBe("true");
    expect(s.get("hasar_gizle")).toBe("true");
    const m = new URLSearchParams(apiSorgusu({ ...VARSAYILAN_FILTRE, marka_anahtar: "renault", model_anahtar: "clio" }, 1, 10));
    expect([m.get("marka_anahtar"), m.get("model_anahtar"), m.get("marka")]).toEqual(["renault", "clio", null]);
  });

  it("hasar gizleme yalnızca kapalıyken URL'ye yazılır", () => {
    expect(filtreyiYaz({ ...VARSAYILAN_FILTRE, hasar_gizle: false })).toBe("hasar_gizle=false");
    expect(filtreyiOku(new URLSearchParams("")).hasar_gizle).toBe(true);
  });

  it("liste=1 (Tüm ilanlar) adreste kalır, marka seçiliyken yazılmaz, API'ye gitmez", () => {
    const f = filtreyiOku(new URLSearchParams("liste=1"));
    expect(f.liste).toBe(true);
    expect(filtreyiYaz(f)).toBe("liste=1");
    expect(filtreyiYaz({ ...f, marka_anahtar: "fiat" })).toBe("marka=fiat");
    expect(apiSorgusu(f, 1, 20)).not.toContain("liste");
  });
});
