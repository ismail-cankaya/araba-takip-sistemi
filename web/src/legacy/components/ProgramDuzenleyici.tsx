"use client";

import { GUN_ADLARI, type ProgramSatiri, SITE_ADLARI, type TaramaSitesi } from "@/legacy/lib/api";

const SITELER: TaramaSitesi[] = ["arabam", "sahibinden"];

export default function ProgramDuzenleyici({ satirlar, degisti }: {
  satirlar: ProgramSatiri[];
  degisti: (s: ProgramSatiri[]) => void;
}) {
  const guncelle = (i: number, d: Partial<ProgramSatiri>) =>
    degisti(satirlar.map((s, j) => (j === i ? { ...s, ...d } : s)));
  const ekle = () => degisti([...satirlar, { gunler: [0, 1, 2, 3, 4, 5, 6], saat: "09:00", mod: "hizli", siteler: ["arabam"] }]);

  return (
    <div className="program">
      {satirlar.length === 0 && <p className="soluk">Henüz program satırı yok.</p>}
      {satirlar.map((s, i) => (
        <div className="program-satiri" key={i}>
          <div className="gunler" role="group" aria-label="Günler">
            {GUN_ADLARI.map((ad, g) => {
              const secili = s.gunler.includes(g);
              return (
                <button type="button" key={ad} className={secili ? "gun secili" : "gun"} aria-pressed={secili}
                  onClick={() => guncelle(i, { gunler: secili ? s.gunler.filter((x) => x !== g) : [...s.gunler, g].sort() })}>
                  {ad}
                </button>
              );
            })}
          </div>
          <input type="time" value={s.saat} onChange={(e) => guncelle(i, { saat: e.target.value })} aria-label="Saat" />
          <select value={s.mod} onChange={(e) => guncelle(i, { mod: e.target.value as ProgramSatiri["mod"] })} aria-label="Mod">
            <option value="hizli">Hızlı (yalnız liste)</option>
            <option value="detayli">Detaylı (açıklamalar da)</option>
          </select>
          {SITELER.map((site) => (
            <label key={site}>
              <input type="checkbox" checked={s.siteler.includes(site)}
                onChange={(e) => guncelle(i, { siteler: e.target.checked ? [...s.siteler, site] : s.siteler.filter((x) => x !== site) })} />
              {SITE_ADLARI[site]}
            </label>
          ))}
          <button type="button" className="tehlike" onClick={() => degisti(satirlar.filter((_, j) => j !== i))}>Sil</button>
          {(s.gunler.length === 0 || s.siteler.length === 0) && (
            <small className="hata">En az bir gün ve bir site seçin.</small>
          )}
        </div>
      ))}
      <button type="button" onClick={ekle}>+ Program satırı ekle</button>
    </div>
  );
}
