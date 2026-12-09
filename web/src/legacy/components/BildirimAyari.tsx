"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { api } from "@/legacy/lib/api";

function anahtarBaytlari(b64: string): Uint8Array<ArrayBuffer> {
  const dolgu = "=".repeat((4 - (b64.length % 4)) % 4);
  const ham = atob((b64 + dolgu).replace(/-/g, "+").replace(/_/g, "/"));
  const dizi = new Uint8Array(new ArrayBuffer(ham.length));
  for (let i = 0; i < ham.length; i++) dizi[i] = ham.charCodeAt(i);
  return dizi;
}

export default function BildirimAyari() {
  const destek = useSyncExternalStore(
    () => () => {},
    () => window.isSecureContext && "serviceWorker" in navigator && "PushManager" in window,
    () => null,
  );
  const [abone, setAbone] = useState(false);
  const [durum, setDurum] = useState<string | null>(null);

  useEffect(() => {
    if (destek) navigator.serviceWorker.ready.then((k) => k.pushManager.getSubscription()).then((a) => setAbone(!!a)).catch(() => {});
  }, [destek]);

  async function ac() {
    try {
      if ((await Notification.requestPermission()) !== "granted") {
        setDurum("Bildirim izni verilmedi; tarayıcı ayarlarından izin verebilirsiniz.");
        return;
      }
      const { acik_anahtar } = await api<{ acik_anahtar: string }>("/api/push/anahtar");
      const kayit = await navigator.serviceWorker.ready;
      const a = await kayit.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: anahtarBaytlari(acik_anahtar) });
      await api("/api/push/abonelik", { method: "POST", body: JSON.stringify(a.toJSON()) });
      setAbone(true);
      setDurum("Bu cihaz bildirim alacak.");
    } catch (e) {
      setDurum((e as Error).message);
    }
  }

  async function kapat() {
    const a = await (await navigator.serviceWorker.ready).pushManager.getSubscription();
    if (a) {
      await api("/api/push/abonelik", { method: "DELETE", body: JSON.stringify({ endpoint: a.endpoint }) }).catch(() => {});
      await a.unsubscribe();
    }
    setAbone(false);
    setDurum("Bu cihazda bildirimler kapatıldı.");
  }

  async function dene() {
    const r = await api<{ gonderilen: number }>("/api/push/deneme", { method: "POST" });
    setDurum(r.gonderilen ? `${r.gonderilen} cihaza deneme bildirimi gönderildi.` : "Abone cihaz yok.");
  }

  if (destek === null) return null;
  return (
    <div className="kart" style={{ marginBottom: 16 }}>
      <b>Bildirimler</b>{" "}
      {!destek ? (
        <span className="soluk">Bu tarayıcı/adres push bildirimi desteklemiyor (güvenli adres gerekir: 127.0.0.1 ya da Tailscale HTTPS; iPhone&apos;da önce ana ekrana ekleyin).</span>
      ) : abone ? (
        <><button onClick={dene}>Deneme bildirimi</button> <button onClick={kapat}>Bu cihazda kapat</button></>
      ) : (
        <button onClick={ac}>Bu cihazda bildirim al</button>
      )}
      {durum && <span className="soluk" style={{ marginLeft: 8 }}>{durum}</span>}
      <div className="soluk" style={{ fontSize: 12, marginTop: 6 }}>Telegram mesajlarının aynısı (kayıt özeti, bakma zamanı) bu cihaza da gelir.</div>
    </div>
  );
}
