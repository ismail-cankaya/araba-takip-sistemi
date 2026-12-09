"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { tarihSaat, tl } from "@/shared/lib/bicim";
import { Bolum } from "@/shared/ui";
import type { IlanDetay } from "../types";

const gun = (t: number) => new Date(t).toLocaleDateString("tr-TR", { timeZone: "Europe/Istanbul", day: "2-digit", month: "short" });

function Grafik({ ilan }: { ilan: IlanDetay }) {
  // Fiyat basamaklı değişir; son görülme anına kadar son fiyatı uzat.
  const veri = ilan.fiyat_gecmisi.map((n) => ({ t: new Date(n.zaman).getTime(), fiyat: n.fiyat }));
  const son = new Date(ilan.son_gorulme).getTime();
  if (veri.length && son > veri[veri.length - 1].t) veri.push({ t: son, fiyat: veri[veri.length - 1].fiyat });
  const eksen = { fontSize: 12, fill: "var(--soluk)" };
  return (
    <div className="h-60 w-full">
      <ResponsiveContainer>
        <LineChart data={veri} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--cizgi)" vertical={false} />
          <XAxis dataKey="t" type="number" scale="time" domain={["dataMin", "dataMax"]} tickFormatter={gun}
                 tick={eksen} stroke="var(--cizgi)" />
          <YAxis width={64} tick={eksen} stroke="var(--cizgi)"
                 domain={[(d: number) => Math.floor((d * 0.97) / 1000) * 1000, (d: number) => Math.ceil((d * 1.03) / 1000) * 1000]}
                 tickFormatter={(v: number) => `${Math.round(v / 1000).toLocaleString("tr-TR")} bin`} />
          <Tooltip contentStyle={{ background: "var(--kart)", border: "1px solid var(--cizgi)", borderRadius: 12, color: "var(--yazi)" }}
                   labelFormatter={(t) => tarihSaat(new Date(Number(t)).toISOString())}
                   formatter={(v) => [tl(Number(v)), "Fiyat"]} />
          <Line type="stepAfter" dataKey="fiyat" stroke="var(--plaka)" strokeWidth={2.5} dot={{ r: 3, fill: "var(--plaka)" }}
                isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function FiyatGecmisi({ ilan }: { ilan: IlanDetay }) {
  const birlesik = ilan.arac_ilan_sayisi > 1;
  return (
    <Bolum baslik="Fiyat geçmişi" aciklama={birlesik ? `Bu aracın ${ilan.arac_ilan_sayisi} ilanının birleşik geçmişi.` : undefined}>
      <Grafik ilan={ilan} />
      <table className="mt-4 w-full text-sm">
        <thead>
          <tr className="border-b border-cizgi text-left text-xs text-soluk">
            <th className="py-2 font-medium">Zaman</th>
            {birlesik && <th className="py-2 font-medium">İlan</th>}
            <th className="py-2 text-right font-medium">Fiyat</th>
          </tr>
        </thead>
        <tbody>
          {[...ilan.fiyat_gecmisi].reverse().map((f, n) => (
            <tr key={n} className="border-b border-cizgi last:border-0">
              <td className="py-2">{tarihSaat(f.zaman)}</td>
              {birlesik && <td className="py-2">{f.ilan_id === ilan.id ? "bu ilan" : f.kaynak}</td>}
              <td className="rakam py-2 text-right">{tl(f.fiyat)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Bolum>
  );
}
