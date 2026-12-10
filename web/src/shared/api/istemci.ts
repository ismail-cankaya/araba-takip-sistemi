// Python API çağrıları. Tarayıcıda göreli "/api/..." (Next proxy), sunucuda API_URL.

export class ApiHatasi extends Error {
  constructor(public durum: number, message: string, public govde: unknown) {
    super(message);
    this.name = "ApiHatasi";
  }
}

function taban(): string {
  if (typeof window !== "undefined") return "";
  return process.env.API_URL ?? "http://127.0.0.1:8000";
}

type DogrulamaHatasi = { type?: string; loc?: (string | number)[]; msg?: string; ctx?: Record<string, unknown> };

function kural(h: DogrulamaHatasi): string {
  const c = h.ctx ?? {};
  switch (h.type) {
    case "missing": return "zorunlu";
    case "string_too_short": return c.min_length === 1 ? "boş olamaz" : `en az ${c.min_length} karakter olmalı`;
    case "string_too_long": return `en fazla ${c.max_length} karakter olmalı`;
    case "too_short": return `en az ${c.min_length} seçim gerekli`;
    case "too_long": return `en fazla ${c.max_length} seçim olabilir`;
    case "greater_than": return `${c.gt} değerinden büyük olmalı`;
    case "greater_than_equal": return `en az ${c.ge} olmalı`;
    case "less_than": return `${c.lt} değerinden küçük olmalı`;
    case "less_than_equal": return `en fazla ${c.le} olmalı`;
    case "int_parsing": case "int_type": case "float_parsing": case "float_type": return "sayı olmalı";
    case "string_pattern_mismatch": return "biçimi geçersiz";
    case "literal_error": case "enum": return "geçersiz seçim";
    case "value_error": return (h.msg ?? "").replace(/^Value error, /, "");
    default: return h.msg ?? "geçersiz";
  }
}

/** FastAPI 422 ayrıntısını "alan: sorun; ..." biçiminde okunur metne çevirir. */
function dogrulamaMetni(detail: DogrulamaHatasi[]): string {
  return detail.map((h) => {
    const alan = [...(h.loc ?? [])].reverse().find((p): p is string => typeof p === "string" && p !== "body");
    return alan ? `${alan.replaceAll("_", " ")}: ${kural(h)}` : kural(h);
  }).join("; ");
}

export async function api<T>(yol: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${taban()}${yol}`, {
    cache: "no-store",
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!r.ok) {
    let govde: unknown = null;
    let mesaj = r.statusText || `Hata ${r.status}`;
    try {
      govde = await r.json();
      const detail = (govde as { detail?: unknown } | null)?.detail;
      if (typeof detail === "string") mesaj = detail;
      else if (Array.isArray(detail)) mesaj = dogrulamaMetni(detail);
      else if (detail !== undefined) mesaj = JSON.stringify(detail);
    } catch {}
    throw new ApiHatasi(r.status, mesaj, govde);
  }
  return r.status === 204 ? (undefined as T) : r.json();
}

/** JSON gövdeli yazma isteği kısayolu. */
export const gonder = <T>(yol: string, method: "POST" | "PUT" | "PATCH" | "DELETE", govde?: unknown) =>
  api<T>(yol, { method, body: govde === undefined ? undefined : JSON.stringify(govde) });

export const hataMetni = (e: unknown) => (e instanceof Error ? e.message : String(e));
