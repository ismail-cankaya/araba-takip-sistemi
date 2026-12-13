import {
  CarFront, HandCoins, History, House, Newspaper, Radar, Search, Settings, SlidersHorizontal, Wallet,
  type LucideIcon,
} from "lucide-react";

export type MenuOgesi = { yol: string; ad: string; ikon: LucideIcon; alt?: boolean };
export type MenuGrubu = { grup: string | null; ogeler: MenuOgesi[] };

/** Tek menü tanımı: sol menü ve alt çubuk buradan üretilir. `alt: true` olanlar telefonda alt çubukta. */
export const MENU: MenuGrubu[] = [
  { grup: "Takip", ogeler: [
    { yol: "/", ad: "Ana sayfa", ikon: House, alt: true },
    { yol: "/ilanlar", ad: "İlanlar", ikon: CarFront, alt: true },
  ] },
  { grup: "Toplama", ogeler: [
    { yol: "/aramalar", ad: "Aramalar", ikon: Search, alt: true },
    { yol: "/taramalar", ad: "Taramalar", ikon: Radar, alt: true },
    { yol: "/kayitlar", ad: "Kayıtlar", ikon: History },
  ] },
  { grup: "Araçlar", ogeler: [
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

/** Menüde ayrı öğesi olmayan, başka bir öğeye ait sayfalar: model piyasa sayfaları İlanlar sekmesinin parçası. */
const EK_YOLLAR: Record<string, string[]> = { "/ilanlar": ["/piyasa"] };

/** "/" yalnız tam eşleşir; diğerleri alt yolları da kapsar ("/ilanlar/5" → İlanlar). */
export function aktifMi(yol: string, pathname: string): boolean {
  if (yol === "/") return pathname === "/";
  return [yol, ...(EK_YOLLAR[yol] ?? [])].some((y) => pathname === y || pathname.startsWith(`${y}/`));
}
