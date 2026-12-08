import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Araba Fiyat Takip",
    short_name: "Araba Takip",
    description: "Kişisel araba ilanı fiyat takibi",
    start_url: "/ilanlar",
    display: "standalone",
    background_color: "#f5f6f8",
    theme_color: "#1f6feb",
    lang: "tr",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
