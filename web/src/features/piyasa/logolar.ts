/** `public/markalar/` altında logosu olan markalar (dosya adı = marka_anahtar). Kaynak: KAYNAK.md. */
export const LOGOLU_MARKALAR: readonly string[] = [
  "chevrolet", "citroen", "dacia", "fiat", "ford", "honda", "hyundai", "kia", "lada", "mazda", "mitsubishi", "nissan",
  "opel", "peugeot", "proton", "renault", "seat", "skoda", "subaru", "suzuki", "tata", "toyota", "volkswagen", "volvo",
];

const KUME = new Set(LOGOLU_MARKALAR);

export const markaLogosu = (anahtar: string): string | null => (KUME.has(anahtar) ? `/markalar/${anahtar}.svg` : null);

/** Logosu olmayan marka için yedek: çok kelimeli adlarda ilk iki kelimenin, tek kelimede adın baş harfi. */
export function basHarfler(ad: string | null, anahtar: string): string {
  const kelimeler = (ad ?? anahtar).split(/[\s-]+/).filter(Boolean);
  return kelimeler.slice(0, 2).map((k) => k[0].toLocaleUpperCase("tr-TR")).join("");
}
