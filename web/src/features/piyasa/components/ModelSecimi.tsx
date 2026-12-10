import { Select } from "@/shared/ui";
import { modelAnahtari, type ModelSatiri } from "../types";

export function ModelSecimi({ modeller, deger, degisti, id }: { modeller: ModelSatiri[]; deger: string; degisti: (v: string) => void; id?: string }) {
  return (
    <Select id={id} value={deger} onChange={(e) => degisti(e.target.value)} aria-label={id ? undefined : "Model"}>
      {modeller.map((m) => (
        <option key={modelAnahtari(m)} value={modelAnahtari(m)}>{m.marka} {m.model} ({m.adet})</option>
      ))}
    </Select>
  );
}
