"use client";

import { useQueryClient } from "@tanstack/react-query";
import { Play } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button } from "@/shared/ui";
import { taramaBaslat } from "../api";
import { TARAMA_ANAHTARI } from "../hooks";
import type { TaramaModu, TaramaSitesi } from "../types";

/** Elle tarama: Hızlı / Detaylı; sınır uyarısında "Yine de tara". */
export function TaramaDugmeleri({ aramaId, siteler }: { aramaId: number; siteler: TaramaSitesi[] }) {
  const qc = useQueryClient();
  const [durum, setDurum] = useState<{ mesaj: string; hata: boolean } | null>(null);
  const [zorla, setZorla] = useState<TaramaModu | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);

  async function baslat(mod: TaramaModu, zorlaIle = false) {
    setCalisiyor(true);
    try {
      const r = await taramaBaslat(aramaId, mod, siteler, zorlaIle);
      if (r.tamam) {
        setZorla(null);
        setDurum({ mesaj: "Sıraya eklendi.", hata: false });
        qc.invalidateQueries({ queryKey: TARAMA_ANAHTARI });
        qc.invalidateQueries({ queryKey: ["panel"] });
      } else {
        setZorla(r.zorla_gerekli ? mod : null);
        setDurum({ mesaj: r.mesaj, hata: true });
      }
    } catch (e) {
      setDurum({ mesaj: e instanceof Error ? e.message : String(e), hata: true });
    } finally {
      setCalisiyor(false);
    }
  }

  if (siteler.length === 0) return <p className="text-sm text-soluk">Taranacak site linki yok; aramaya bir site linki ekleyin.</p>;
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <Button disabled={calisiyor} onClick={() => baslat("hizli")}><Play className="size-4" aria-hidden />Hızlı tara</Button>
        <Button disabled={calisiyor} onClick={() => baslat("detayli")}>Detaylı tara</Button>
        {zorla && <Button varyant="birincil" disabled={calisiyor} onClick={() => baslat(zorla, true)}>Yine de tara</Button>}
      </div>
      {durum && (
        <p role="status" className={durum.hata ? "text-sm text-kirmizi" : "text-sm text-dusus"}>
          {durum.mesaj}{" "}
          {!durum.hata && <Link href="/taramalar" className="font-medium text-plaka hover:underline">Taramalar&apos;da izle</Link>}
        </p>
      )}
    </div>
  );
}
