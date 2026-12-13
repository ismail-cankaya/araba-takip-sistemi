import {
  BookOpen, CarFront, ChartLine, HandCoins, History, House, Newspaper, Radar, Search, Settings, SlidersHorizontal, Wallet,
  type LucideIcon,
} from "lucide-react";

export type MenuOgesi = { yol: string; ad: string; ikon: LucideIcon; alt?: boolean };
export type MenuGrubu = { grup: string | null; ogeler: MenuOgesi[] };

/** Tek menü tanımı: sol menü ve alt çubuk buradan üretilir. `alt: true` olanlar telefonda alt çubukta. */
export const MENU: MenuGrubu[] = [
  { grup: "Takip", ogeler: [
    { yol: "/", ad: "Ana sayfa", ikon: House, alt: true },
    { yol: "/ilanlar", ad: "İlanlar", ikon: CarFront, alt: true },
    { yol: "/piyasa", ad: "Piyasa", ikon: ChartLine },
  ] },
  { grup: "Toplama", ogeler: [
    { yol: "/aramalar", ad: "Aramalar", ikon: Search, alt: true },
    { yol: "/taramalar", ad: "Taramalar", ikon: Radar, alt: true },
    { yol: "/kayitlar", ad: "Kayıtlar", ikon: History },
  ] },
  { grup: "Araçlar", ogeler: [
    { yol: "/rehber", ad: "Marka Rehberi", ikon: BookOpen },
    { yol: "/maliyet", ad: "Maliyet", ikon: Wallet },
    { yol: "/satici", ad: "Aracımı satarsam", ikon: HandCoins },
    { yol: "/ozet", ad: "Günlük özet", ikon: Newspaper },
  ] },
  { grup: null, ogeler: [
    { yol: "/tercihler", ad: "Tercihler", ikon: SlidersHorizontal },
    { yol: "/ayarlar", ad: "Ayarlar", ikon: Settings },
  ] },
];

const TUMU = MENU.flatMap((g) => g.ogeler);
export const ALT_MENU = TUMU.filter((o) => o.alt);
export const DIGER_MENU = TUMU.filter((o) => !o.alt);

/** "/" yalnız tam eşleşir; diğerleri alt yolları da kapsar ("/ilanlar/5" → İlanlar). */
export function aktifMi(yol: string, pathname: string): boolean {
  if (yol === "/") return pathname === "/";
  return pathname === yol || pathname.startsWith(`${yol}/`);
}
