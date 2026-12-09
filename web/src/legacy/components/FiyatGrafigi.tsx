"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type Nokta = { zaman: string; fiyat: number };

const gun = (s: string) =>
  new Date(s).toLocaleDateString("tr-TR", { timeZone: "Europe/Istanbul", day: "2-digit", month: "short" });

export default function FiyatGrafigi({ noktalar, sonGorulme }: { noktalar: Nokta[]; sonGorulme: string }) {
  // Fiyat basamaklı değişir; son görülme anına kadar son fiyatı uzat.
  const veri = noktalar.map((n) => ({ t: new Date(n.zaman).getTime(), fiyat: n.fiyat }));
  const son = new Date(sonGorulme).getTime();
  if (veri.length && son > veri[veri.length - 1].t) veri.push({ t: son, fiyat: veri[veri.length - 1].fiyat });

  return (
    <div style={{ width: "100%", height: 240 }}>
      <ResponsiveContainer>
        <LineChart data={veri} margin={{ top: 10, right: 16, bottom: 0, left: 8 }}>
          <CartesianGrid stroke="#e3e7ee" vertical={false} />
          <XAxis dataKey="t" type="number" scale="time" domain={["dataMin", "dataMax"]}
            tickFormatter={(t) => gun(new Date(t).toISOString())} tick={{ fontSize: 12, fill: "#5b6475" }} />
          <YAxis width={80} tick={{ fontSize: 12, fill: "#5b6475" }}
            domain={[(d: number) => Math.floor((d * 0.97) / 1000) * 1000, (d: number) => Math.ceil((d * 1.03) / 1000) * 1000]}
            tickFormatter={(v: number) => v.toLocaleString("tr-TR")} />
          <Tooltip
            labelFormatter={(t) => new Date(Number(t)).toLocaleString("tr-TR", { timeZone: "Europe/Istanbul" })}
            formatter={(v) => [`${Number(v).toLocaleString("tr-TR")} ₺`, "Fiyat"]} />
          <Line type="stepAfter" dataKey="fiyat" stroke="#1f6feb" strokeWidth={2} dot={{ r: 3 }} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
