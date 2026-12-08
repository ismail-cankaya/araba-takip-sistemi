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

// Web push: sunucudaki bildirimler (kayıt özeti, bakma zamanı) bu cihazda gösterilir.
self.addEventListener("push", (e) => {
  let v = { baslik: "Araba Fiyat Takip", govde: "", url: "/ilanlar" };
  try { v = { ...v, ...e.data.json() }; } catch {}
  e.waitUntil(self.registration.showNotification(v.baslik, {
    body: v.govde, icon: "/icon-192.png", badge: "/icon-192.png", data: { url: v.url },
  }));
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = new URL(e.notification.data?.url || "/ilanlar", self.location.origin).href;
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((pencereler) => {
    const acik = pencereler.find((p) => p.url.startsWith(self.location.origin));
    if (acik) return acik.navigate(url).then((p) => (p || acik).focus());
    return self.clients.openWindow(url);
  }));
});
