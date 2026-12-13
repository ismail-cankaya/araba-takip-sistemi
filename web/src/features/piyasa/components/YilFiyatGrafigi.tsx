"use client";

import { useRouter } from "next/navigation";
import { Bar, CartesianGrid, Cell, ComposedChart, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { tl } from "@/shared/lib/bicim";
import { BANT_ADI, BANT_RENGI, bant } from "../bant";
import type { ModelOzetVerisi, YilBandi } from "../types";

const EKSEN = { fontSize: 12, fill: "var(--soluk)" };
const IPUCU = { background: "var(--kart)", border: "1px solid var(--cizgi)", borderRadius: 12, color: "var(--yazi)" };
const bin = (v: number) => `${Math.round(v / 1000).toLocaleString("tr-TR")} bin`;

/** Tüm yıllar: her yıl için en düşük–en yüksek aralık çubuğu ve ortanca noktası; az verili yıllar soluk. */
function TumYillar({ yillar }: { yillar: YilBandi[] }) {
  const veri = yillar.map((y) => ({ ...y, aralik: [y.en_dusuk, Math.max(y.en_yuksek, y.en_dusuk + 1)] }));
  return (
    <ResponsiveContainer>
      <ComposedChart data={veri} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--cizgi)" vertical={false} />
        <XAxis dataKey="yil" tick={EKSEN} stroke="var(--cizgi)" />
        <YAxis width={64} tick={EKSEN} stroke="var(--cizgi)" tickFormatter={bin} domain={["auto", "auto"]} />
        <Tooltip contentStyle={IPUCU} cursor={{ fill: "var(--zemin)" }}
                 content={({ active, payload }) => {
                   const y = active && payload?.[0]?.payload as YilBandi | undefined;
                   if (!y) return null;
                   return (
                     <div style={IPUCU} className="px-3 py-2 text-sm">
                       <p className="font-semibold">{y.yil} · {y.adet} ilan{y.az_veri ? " · az veri" : ""}</p>
                       <p>En düşük {tl(y.en_dusuk)}</p><p>Ortanca {tl(y.ortanca)}</p><p>En yüksek {tl(y.en_yuksek)}</p>
                     </div>
                   );
                 }} />
        <Bar dataKey="aralik" radius={4} isAnimationActive={false}>
          {veri.map((y) => <Cell key={y.yil} fill="var(--plaka)" fillOpacity={y.az_veri ? 0.25 : 0.55} />)}
        </Bar>
        <Scatter dataKey="ortanca" fill="var(--yazi)" isAnimationActive={false} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

/** Seçili yıl: ilanlar ucuzdan pahalıya sıralı, banda göre renkli; noktaya dokununca ilan açılır. */
function TekYil({ b, ozet }: { b: YilBandi; ozet: ModelOzetVerisi }) {
  const router = useRouter();
  const noktalar = ozet.dagilim.filter((d) => d.yil === b.yil).sort((x, y) => x.fiyat - y.fiyat)
    .map((d, n) => ({ ...d, sira: n + 1, bant: bant(d.fiyat, b) }));
  return (
    <ResponsiveContainer>
      <ScatterChart margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--cizgi)" />
        <XAxis dataKey="sira" type="number" domain={[0, noktalar.length + 1]} tick={EKSEN} stroke="var(--cizgi)" allowDecimals={false}
               name="Sıra" label={{ value: "ucuzdan pahalıya", position: "insideBottomRight", offset: -2, ...EKSEN }} />
        <YAxis dataKey="fiyat" type="number" width={64} tick={EKSEN} stroke="var(--cizgi)" tickFormatter={bin} domain={["auto", "auto"]} />
        <Tooltip contentStyle={IPUCU} content={({ active, payload }) => {
          const d = active && payload?.[0]?.payload as (typeof noktalar)[number] | undefined;
          if (!d) return null;
          return <div style={IPUCU} className="px-3 py-2 text-sm">{tl(d.fiyat)} · {BANT_ADI[d.bant]}</div>;
        }} />
        <Scatter data={noktalar} isAnimationActive={false} className="cursor-pointer"
                 onClick={(n) => {
                   const id = (n as unknown as { payload?: { ilan_id?: number } }).payload?.ilan_id;
                   if (id) router.push(`/ilanlar/${id}`);
                 }}>
          {noktalar.map((d) => <Cell key={d.ilan_id} fill={BANT_RENGI[d.bant]} />)}
        </Scatter>
      </ScatterChart>
    </ResponsiveContainer>
  );
}

export function YilFiyatGrafigi({ ozet, yil }: { ozet: ModelOzetVerisi; yil: number | null }) {
  const b = yil != null ? ozet.yillar.find((y) => y.yil === yil) : undefined;
  return <div className="h-72 w-full">{b ? <TekYil b={b} ozet={ozet} /> : <TumYillar yillar={ozet.yillar} />}</div>;
}
