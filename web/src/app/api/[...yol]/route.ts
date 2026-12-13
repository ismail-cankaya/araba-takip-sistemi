// Tarayıcıdan gelen /api/* isteklerini Python API'ye iletir.
// API adresi çalışma zamanında okunur (Docker'da http://api:8000).
import type { NextRequest } from "next/server";

const API_URL = () => process.env.API_URL ?? "http://127.0.0.1:8000";

async function ilet(req: NextRequest, { params }: { params: Promise<{ yol: string[] }> }) {
  const { yol } = await params;
  const hedef = `${API_URL()}/api/${yol.map(encodeURIComponent).join("/")}${req.nextUrl.search}`;
  const govde = ["GET", "HEAD"].includes(req.method) ? undefined : await req.text();
  const yanit = await fetch(hedef, {
    method: req.method,
    headers: {
      "Content-Type": req.headers.get("content-type") ?? "application/json",
      // Telegram linkleri telefonda da açılsın diye API, arayüzün hangi adresten açıldığını öğrenir.
      "X-Arayuz-Adresi": req.headers.get("x-forwarded-host") ?? req.headers.get("host") ?? "",
    },
    body: govde,
    cache: "no-store",
  });
  return new Response(yanit.status === 204 ? null : await yanit.text(), {
    status: yanit.status,
    headers: { "Content-Type": yanit.headers.get("content-type") ?? "application/json" },
  });
}

export { ilet as GET, ilet as POST, ilet as PUT, ilet as PATCH, ilet as DELETE };
