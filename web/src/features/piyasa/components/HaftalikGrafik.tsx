"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Bolum } from "@/shared/ui";
import type { PiyasaOzeti } from "../types";

const EKSEN = { fontSize: 12, fill: "var(--soluk)" };
const IPUCU = { background: "var(--kart)", border: "1px solid var(--cizgi)", borderRadius: 12, color: "var(--yazi)" };
const bin = (v: number) => `${Math.round(v / 1000).toLocaleString("tr-TR")} bin`;
const tlMetni = (v: number) => `${v.toLocaleString("tr-TR")} ₺`;

export function HaftalikGrafik({ p }: { p: PiyasaOzeti }) {
  return (
    <Bolum baslik="Haftalık medyan ilan fiyatı">
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <LineChart data={p.haftalik} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="var(--cizgi)" vertical={false} />
            <XAxis dataKey="hafta" tick={EKSEN} stroke="var(--cizgi)"
                   tickFormatter={(h: string) => new Date(h).toLocaleDateString("tr-TR", { day: "2-digit", month: "short" })} />
            <YAxis width={64} tick={EKSEN} stroke="var(--cizgi)" tickFormatter={bin}
                   domain={[(d: number) => Math.floor((d * 0.97) / 1000) * 1000, (d: number) => Math.ceil((d * 1.03) / 1000) * 1000]} />
            <Tooltip contentStyle={IPUCU} formatter={(v, _a, o) => [`${tlMetni(Number(v))} (${o.payload.adet} ilan)`, "Medyan"]}
                     labelFormatter={(h) => `${new Date(String(h)).toLocaleDateString("tr-TR")} haftası`} />
            <Line type="monotone" dataKey="medyan" stroke="var(--plaka)" strokeWidth={2.5} dot={{ r: 3, fill: "var(--plaka)" }}
                  isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Bolum>
  );
}
