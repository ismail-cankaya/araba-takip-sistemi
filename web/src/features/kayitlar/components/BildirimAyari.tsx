"use client";

import { Bell, BellOff, Send } from "lucide-react";
import { useEffect, useState, useSyncExternalStore } from "react";
import { hataMetni } from "@/shared/api/istemci";
import { Bolum, Button } from "@/shared/ui";
import { aboneliktenCik, aboneOl, denemeGonder, pushAnahtari } from "../api";

function anahtarBaytlari(b64: string): Uint8Array<ArrayBuffer> {
  const dolgu = "=".repeat((4 - (b64.length % 4)) % 4);
  const ham = atob((b64 + dolgu).replace(/-/g, "+").replace(/_/g, "/"));
  const dizi = new Uint8Array(new ArrayBuffer(ham.length));
  for (let i = 0; i < ham.length; i++) dizi[i] = ham.charCodeAt(i);
  return dizi;
}

/** Bu cihazda push bildirimi: izin, abone ol / kapat, deneme. */
export function BildirimAyari() {
  const destek = useSyncExternalStore(
    () => () => {},
    () => window.isSecureContext && "serviceWorker" in navigator && "PushManager" in window,
    () => null,
  );
  const [abone, setAbone] = useState(false);
  const [durum, setDurum] = useState<string | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);

  useEffect(() => {
    if (destek) navigator.serviceWorker.ready.then((k) => k.pushManager.getSubscription()).then((a) => setAbone(!!a)).catch(() => {});
  }, [destek]);

  async function calistir(is: () => Promise<void>) {
    setCalisiyor(true);
    try { await is(); } catch (e) { setDurum(hataMetni(e)); } finally { setCalisiyor(false); }
  }

  const ac = () => calistir(async () => {
    if ((await Notification.requestPermission()) !== "granted") {
      setDurum("Bildirim izni verilmedi; tarayıcı ayarlarından izin verebilirsiniz.");
      return;
    }
    const { acik_anahtar } = await pushAnahtari();
    const kayit = await navigator.serviceWorker.ready;
    const a = await kayit.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: anahtarBaytlari(acik_anahtar) });
    await aboneOl(a.toJSON());
    setAbone(true);
    setDurum("Bu cihaz bildirim alacak.");
  });

  const kapat = () => calistir(async () => {
    const a = await (await navigator.serviceWorker.ready).pushManager.getSubscription();
    if (a) {
      await aboneliktenCik(a.endpoint).catch(() => {});
      await a.unsubscribe();
    }
    setAbone(false);
    setDurum("Bu cihazda bildirimler kapatıldı.");
  });

  const dene = () => calistir(async () => {
    const r = await denemeGonder();
    setDurum(r.gonderilen ? `${r.gonderilen} cihaza deneme bildirimi gönderildi.` : "Abone cihaz yok.");
  });

  if (destek === null) return null;
  return (
    <Bolum baslik="Bildirimler" aciklama="Telegram mesajlarının aynısı (kayıt özeti, bakma zamanı) bu cihaza da gelir.">
      {!destek ? (
        <p className="text-sm text-soluk">
          Bu tarayıcı ya da adres push bildirimi desteklemiyor. Güvenli adres gerekir: 127.0.0.1 ya da Tailscale HTTPS; iPhone&apos;da önce ana
          ekrana ekleyin.
        </p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {abone ? (
            <>
              <Button disabled={calisiyor} onClick={dene}><Send className="size-4" aria-hidden />Deneme bildirimi</Button>
              <Button varyant="hayalet" disabled={calisiyor} onClick={kapat}><BellOff className="size-4" aria-hidden />Bu cihazda kapat</Button>
            </>
          ) : (
            <Button varyant="birincil" disabled={calisiyor} onClick={ac}><Bell className="size-4" aria-hidden />Bu cihazda bildirim al</Button>
          )}
        </div>
      )}
      {durum && <p role="status" className="mt-2 text-sm text-soluk">{durum}</p>}
    </Bolum>
  );
}
