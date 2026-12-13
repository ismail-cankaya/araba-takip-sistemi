import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { CanliGorunumBaglantisi, canliGorunumAdresi } from ".";

describe("canlı görünüm bağlantısı", () => {
  it("arayüz hangi adresten açıldıysa canlı görünüm de oradan", () => {
    expect(canliGorunumAdresi("192.168.1.29")).toBe("http://192.168.1.29:6080/vnc.html?autoconnect=1&resize=scale");
    expect(canliGorunumAdresi("araba.tail1234.ts.net")).toBe("http://araba.tail1234.ts.net:6080/vnc.html?autoconnect=1&resize=scale");
    expect(canliGorunumAdresi("")).toBe("http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale");
  });

  it("bağlantı sayfanın adresini kullanır ve yeni sekmede açılır", () => {
    render(<CanliGorunumBaglantisi className="x">Canlı izle</CanliGorunumBaglantisi>);
    const a = screen.getByRole("link", { name: "Canlı izle" });
    expect(a).toHaveAttribute("href", `http://${window.location.hostname}:6080/vnc.html?autoconnect=1&resize=scale`);
    expect(a).toHaveAttribute("target", "_blank");
  });
});
