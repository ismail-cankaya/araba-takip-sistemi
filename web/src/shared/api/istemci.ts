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
