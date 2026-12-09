import type { Metadata, Viewport } from "next";
import Link from "next/link";
import SwKayit from "@/legacy/components/SwKayit";
import { SorguSaglayici } from "@/shared/api/sorgu";
import "@fontsource/barlow/400.css";
import "@fontsource/barlow/500.css";
import "@fontsource/barlow/600.css";
import "@fontsource/barlow-semi-condensed/500.css";
import "@fontsource/barlow-semi-condensed/600.css";
import "@fontsource/barlow-semi-condensed/700.css";
import "@/styles/globals.css";
import "@/legacy/legacy.css";

export const metadata: Metadata = {
  title: "Araba Fiyat Takip",
  description: "Kişisel araba ilanı fiyat takibi",
  appleWebApp: { capable: true, title: "Araba Takip", statusBarStyle: "default" },
  icons: { apple: "/icon-192.png" },
};

export const viewport: Viewport = { themeColor: "#1f6feb", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="tr">
      <body>
        <header className="ust">
          <Link href="/ilanlar" className="logo">Araba Fiyat Takip</Link>
          <nav>
            <Link href="/ilanlar">İlanlar</Link>
            <Link href="/piyasa">Piyasa</Link>
            <Link href="/aramalar">Aramalar</Link>
            <Link href="/taramalar">Taramalar</Link>
            <Link href="/kayitlar">Kayıtlar</Link>
            <Link href="/maliyet">Maliyet</Link>
            <Link href="/satici">Satarsam</Link>
            <Link href="/ozet">Özet</Link>
            <Link href="/tercihler">Tercihler</Link>
            <Link href="/ayarlar">Ayarlar</Link>
          </nav>
        </header>
        <main><SorguSaglayici>{children}</SorguSaglayici></main>
        <SwKayit />
      </body>
    </html>
  );
}
