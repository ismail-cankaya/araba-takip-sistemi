"use client";

import { ChevronDown } from "lucide-react";
import { useEffect, useId, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { cn } from "@/shared/lib/cn";
import {
  durumdakiler, hasarOzetMetni, KAYNAK_ADI, PARCA_ADI, tramerMetni, type HasarDurumu, type HasarOzeti,
} from "@/shared/lib/hasar";

const TON = { yok: "text-soluk", temiz: "text-dusus", var: "text-yazi" };
const KATEGORILER: [HasarDurumu, string][] = [["degisen", "Değişen"], ["boyali", "Boyalı"], ["lokal", "Lokal boyalı"]];

const GENISLIK = 288;
const TAHMINI_YUKSEKLIK = 260;

/** Kutu sabit konumda açılır: tablonun taşma kırpmasına takılmaz; altta yer yoksa yukarı açılır. */
function konum(d: DOMRect | undefined): CSSProperties {
  if (!d) return { position: "fixed" };
  const left = Math.max(8, Math.min(d.left, window.innerWidth - GENISLIK - 8));
  return d.bottom + TAHMINI_YUKSEKLIK > window.innerHeight && d.top > TAHMINI_YUKSEKLIK
    ? { position: "fixed", left, bottom: window.innerHeight - d.top }
    : { position: "fixed", left, top: d.bottom };
}

function Ayrinti({ hasar: h, ihlal, id, stil }: { hasar: HasarOzeti; ihlal: string[]; id: string; stil: CSSProperties }) {
  const satirlar = KATEGORILER.map(([d, ad]) => [ad, durumdakiler(h, d)] as const).filter(([, l]) => l.length);
  return (
    <div id={id} role="region" aria-label="Hasar ayrıntısı" style={stil}
         className="z-30 w-72 max-w-[80vw] rounded-kart border border-cizgi bg-kart p-3 text-left text-sm shadow-lg">
      <ul className="flex flex-col gap-1">
        {satirlar.map(([ad, liste]) => (
          <li key={ad}>
            <span className="font-medium">{ad}: </span>
            {liste.map((k, n) => (
              <span key={k} className={cn(ihlal.includes(k) && "font-semibold text-kirmizi")}>
                {n > 0 && ", "}{PARCA_ADI[k]}
              </span>
            ))}
          </li>
        ))}
        {satirlar.length === 0 && (
          <li className="text-soluk">
            {h.boyasiz && h.degisensiz ? "Boyalı ya da değişen parça yok" : "Parça bilgisi belirtilmemiş"}
          </li>
        )}
        {h.diger.length > 0 && <li><span className="font-medium">Diğer: </span>{h.diger.join(", ")}</li>}
        {h.tramer != null && (
          <li className={cn(ihlal.includes("tramer") && "text-kirmizi")}>
            {h.tramer > 0 ? `Tramer: ${tramerMetni(h.tramer)}` : "Tramer kaydı yok"}
          </li>
        )}
        {h.agir_hasar != null && (
          <li className={cn(h.agir_hasar && "font-semibold text-kirmizi")}>
            {h.agir_hasar ? "Ağır hasar kaydı var" : "Ağır hasar kaydı yok"}
          </li>
        )}
      </ul>
      {h.cakismalar.length > 0 && (
        <div className="mt-2 border-t border-cizgi pt-2">
          <p className="text-xs font-medium text-turuncu">Site ile açıklama farklı (açıklama esas alındı)</p>
          <ul className="mt-1 list-disc pl-4 text-xs text-soluk">{h.cakismalar.map((c) => <li key={c}>{c}</li>)}</ul>
        </div>
      )}
      <p className="mt-2 text-xs text-soluk">Kaynak: {h.kaynaklar.map((k) => KAYNAK_ADI[k] ?? k).join(" + ")}</p>
    </div>
  );
}

/** İlan listesinde tek satır boya/değişen özeti; üzerine gelince ya da dokununca ayrıntı açılır. */
export function HasarSatiri({ hasar, ihlal, className }: { hasar: HasarOzeti | null; ihlal: string[]; className?: string }) {
  const [uzerinde, setUzerinde] = useState(false);
  const [sabit, setSabit] = useState(false);
  const [stil, setStil] = useState<CSSProperties>({ position: "fixed" });
  const dugme = useRef<HTMLButtonElement>(null);
  const id = useId();
  const acik = uzerinde || sabit;
  useLayoutEffect(() => {
    if (acik) setStil(konum(dugme.current?.getBoundingClientRect()));
  }, [acik]);
  useEffect(() => {
    if (!acik) return;
    const kapat = () => { setUzerinde(false); setSabit(false); };  // sabit konumlu kutu sayfayla kaymaz
    window.addEventListener("scroll", kapat, true);
    window.addEventListener("resize", kapat);
    return () => { window.removeEventListener("scroll", kapat, true); window.removeEventListener("resize", kapat); };
  }, [acik]);
  const ozet = hasarOzetMetni(hasar, ihlal);
  const parcalar = ozet.parcalar.map((p, n) => (
    <span key={p.metin} className={cn(p.kirmizi && "font-semibold text-kirmizi", p.uyari && "text-turuncu")}>
      {n > 0 && <span className="text-soluk" aria-hidden> · </span>}{p.metin}
    </span>
  ));
  if (!hasar) return <p className={cn("text-xs", TON.yok, className)}>{parcalar}</p>;
  return (
    <div className={cn("relative w-fit max-w-full", acik ? "z-30" : "z-10", className)}
         onMouseEnter={() => setUzerinde(true)} onMouseLeave={() => setUzerinde(false)}
         onKeyDown={(e) => { if (e.key === "Escape") { setSabit(false); setUzerinde(false); } }}>
      <button ref={dugme} type="button" aria-label={`Hasar ayrıntısı: ${ozet.parcalar.map((p) => p.metin).join(", ")}`}
              aria-expanded={acik} aria-controls={acik ? id : undefined} onClick={() => setSabit((s) => !s)}
              className={cn("flex items-center gap-1 text-left text-xs", TON[ozet.ton])}>
        <span>{parcalar}</span>
        <ChevronDown className={cn("size-3.5 shrink-0 text-soluk transition-transform", acik && "rotate-180")} aria-hidden />
      </button>
      {acik && <Ayrinti hasar={hasar} ihlal={ihlal} id={id} stil={stil} />}
    </div>
  );
}
