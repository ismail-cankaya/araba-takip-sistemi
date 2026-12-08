import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Araba Fiyat Takip",
  description: "Kişisel araba ilanı fiyat takibi",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="tr">
      <body>
        <header className="ust">
          <Link href="/ilanlar" className="logo">Araba Fiyat Takip</Link>
          <nav>
            <Link href="/ilanlar">İlanlar</Link>
            <Link href="/aramalar">Aramalar</Link>
            <Link href="/kayitlar">Kayıtlar</Link>
          </nav>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
