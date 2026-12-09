import { tarihSaat } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { Card } from "@/shared/ui";
import { DURUM_ADLARI, MOD_ADLARI, SITE_ADLARI, TETIK_ADLARI, type TaramaIsi } from "../types";
import { sayacMetni } from "./IsKarti";

const durumRengi = (d: string) => (d === "bitti" ? "text-dusus" : d === "hata" ? "text-kirmizi" : "text-soluk");

function Durum({ i }: { i: TaramaIsi }) {
  return <span className={durumRengi(i.durum)}>{DURUM_ADLARI[i.durum]}{i.sebep && <>: {i.sebep}</>}</span>;
}

/** Biten taramalar: telefonda kart listesi, bilgisayarda tablo. */
export function TaramaGecmisi({ isler }: { isler: TaramaIsi[] }) {
  const TH = "px-3 py-2.5 text-left text-xs font-medium text-soluk";
  return (
    <>
      <ul className="flex flex-col gap-2 lg:hidden">
        {isler.map((i) => (
          <li key={i.id}>
            <Card className="flex flex-col gap-1 p-3 text-sm">
              <div className="flex justify-between gap-2">
                <span className="font-semibold">{i.arama_adi ?? "sahibinden girişi"}</span>
                <span className="text-soluk">{tarihSaat(i.baslangic ?? i.planlanan)}</span>
              </div>
              <span className="text-soluk">{SITE_ADLARI[i.site]} · {MOD_ADLARI[i.mod]} · {TETIK_ADLARI[i.tetikleyen]}</span>
              <span>{sayacMetni(i)}</span>
              <Durum i={i} />
            </Card>
          </li>
        ))}
      </ul>
      <div className="hidden overflow-x-auto rounded-kart border border-cizgi bg-kart lg:block">
        <table className="w-full text-sm">
          <thead className="border-b border-cizgi">
            <tr>
              <th className={TH}>Zaman</th><th className={TH}>Arama</th><th className={TH}>Site</th><th className={TH}>Mod</th>
              <th className={TH}>Tetikleyen</th><th className={TH}>Sonuç</th><th className={TH}>Durum</th>
            </tr>
          </thead>
          <tbody>
            {isler.map((i) => (
              <tr key={i.id} className="border-b border-cizgi last:border-0">
                <td className="rakam px-3 py-2.5 whitespace-nowrap">{tarihSaat(i.baslangic ?? i.planlanan)}</td>
                <td className="px-3">{i.arama_adi ?? "—"}</td>
                <td className="px-3">{SITE_ADLARI[i.site]}</td>
                <td className="px-3">{MOD_ADLARI[i.mod]}</td>
                <td className="px-3">{TETIK_ADLARI[i.tetikleyen]}</td>
                <td className={cn("rakam px-3")}>{sayacMetni(i)}</td>
                <td className="px-3"><Durum i={i} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
