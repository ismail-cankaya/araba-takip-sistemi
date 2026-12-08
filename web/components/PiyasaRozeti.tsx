export default function PiyasaRozeti({ sapma }: { sapma: number | null }) {
  if (sapma == null) return null;
  const yuvarla = Math.round(Math.abs(sapma));
  if (yuvarla < 3) return <span className="rozet piyasa-normal" title="Piyasa değerine yakın">piyasa ≈</span>;
  return sapma < 0
    ? <span className="rozet piyasa-ucuz" title="Piyasa değerinin altında">piyasa −%{yuvarla}</span>
    : <span className="rozet piyasa-pahali" title="Piyasa değerinin üstünde">piyasa +%{yuvarla}</span>;
}
