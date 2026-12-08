// Basit service worker: uygulamanın ana ekrana eklenebilmesi için.
// Veri her zaman ağdan gelir (ev bilgisayarı kapalıysa sayfa açılmaz, bu bilerek böyle).
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  if (e.request.mode !== "navigate") return;
  e.respondWith(
    fetch(e.request).catch(() => new Response(
      "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>" +
      "<body style='font-family:system-ui;padding:24px'><h2>Sisteme ulaşılamıyor</h2>" +
      "<p>Ev bilgisayarı kapalı olabilir ya da Tailscale bağlı değil.</p></body>",
      { headers: { "Content-Type": "text/html; charset=utf-8" } },
    )),
  );
});
