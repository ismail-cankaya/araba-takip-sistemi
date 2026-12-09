import type { Metadata, Viewport } from "next";
import SwKayit from "@/legacy/components/SwKayit";
import { AktifTaramaDurumu } from "@/features/taramalar";
import { SorguSaglayici } from "@/shared/api/sorgu";
import { AppShell } from "@/shared/layout/AppShell";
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

export const viewport: Viewport = { themeColor: "#1C2630", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="tr">
      <body>
        <SorguSaglayici>
          <AppShell durum={<AktifTaramaDurumu yerlesim="yan" />}>{children}</AppShell>
        </SorguSaglayici>
        <SwKayit />
      </body>
    </html>
  );
}
