import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Araba Fiyat Takip",
    short_name: "Araba Takip",
    description: "Kişisel araba ilanı fiyat takibi",
    start_url: "/",
    display: "standalone",
    background_color: "#ECEFF1",
    theme_color: "#1C2630",
    lang: "tr",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
