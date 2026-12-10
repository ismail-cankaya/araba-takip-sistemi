// Sayı, para, mesafe ve tarih biçimleri (Türkçe, İstanbul saati).

const SAAT_DILIMI = "Europe/Istanbul";
type Sayi = number | null | undefined;

export const sayi = (n: Sayi) => (n == null ? "—" : n.toLocaleString("tr-TR"));
export const tl = (n: Sayi) => (n == null ? "—" : `${n.toLocaleString("tr-TR")} ₺`);
export const km = (n: Sayi) => (n == null ? "—" : `${n.toLocaleString("tr-TR")} km`);

export const tarihSaat = (s: string | null | undefined) =>
  s ? new Date(s).toLocaleString("tr-TR", { timeZone: SAAT_DILIMI, dateStyle: "short", timeStyle: "short" }) : "—";

export const saat = (s: string | Date) =>
  new Date(s).toLocaleTimeString("tr-TR", { timeZone: SAAT_DILIMI, hour: "2-digit", minute: "2-digit" });

/** İstanbul takvimine göre YYYY-MM-DD. */
const gunAnahtari = (d: Date) => d.toLocaleDateString("sv-SE", { timeZone: SAAT_DILIMI });
const gunFarki = (a: Date, b: Date) =>
  Math.round((Date.parse(gunAnahtari(b)) - Date.parse(gunAnahtari(a))) / 86_400_000);

/** "az önce", "3 dk önce", "3 saat önce", "dün 22:41", "5 gün önce". */
export function goreceZaman(s: string, simdi: Date = new Date()): string {
  const t = new Date(s);
  const dk = Math.floor((simdi.getTime() - t.getTime()) / 60_000);
  if (dk < 1) return "az önce";
  if (dk < 60) return `${dk} dk önce`;
  const gun = gunFarki(t, simdi);
  if (gun === 0) return `${Math.floor(dk / 60)} saat önce`;
  if (gun === 1) return `dün ${saat(t)}`;
  return `${gun} gün önce`;
}

/** Gelecekteki zaman: "bugün 21:30", "yarın 09:00", "Cuma 09:00". */
export function ileriZaman(s: string, simdi: Date = new Date()): string {
  const t = new Date(s);
  const gun = gunFarki(simdi, t);
  if (gun === 0) return `bugün ${saat(t)}`;
  if (gun === 1) return `yarın ${saat(t)}`;
  return `${t.toLocaleDateString("tr-TR", { timeZone: SAAT_DILIMI, weekday: "long" })} ${saat(t)}`;
}
