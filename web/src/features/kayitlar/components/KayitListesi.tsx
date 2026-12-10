import { ExternalLink } from "lucide-react";
import { sayi, tarihSaat } from "@/shared/lib/bicim";
import { Card } from "@/shared/ui";
import type { Yakalama } from "../types";

/** "50 ilan okundu, 7 yeni, 2 fiyat değişti" */
export const kayitMetni = (k: Yakalama) => `${sayi(k.okunan)} ilan okundu, ${k.yeni} yeni, ${k.fiyat_degisen} fiyat değişti`;

function Durum({ k }: { k: Yakalama }) {
  return k.durum === "tamam" ? <span className="text-dusus">tamam</span> : <span className="text-kirmizi">hata: {k.hata_mesaji}</span>;
}

export function KayitListesi({ kayitlar }: { kayitlar: Yakalama[] }) {
  const TH = "px-3 py-2.5 text-left text-xs font-medium text-soluk";
  return (
    <>
      <ul className="flex flex-col gap-2 lg:hidden">
        {kayitlar.map((k) => (
          <li key={k.id}>
            <Card className="flex flex-col gap-1 p-3 text-sm">
              <div className="flex justify-between gap-2">
                <span className="font-semibold">{k.arama_adi}</span>
                <span className="text-soluk">{tarihSaat(k.zaman)}</span>
              </div>
              <a href={k.sayfa_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-plaka">
                {k.kaynak}{k.sayfa_no != null && `, sayfa ${k.sayfa_no}`}<ExternalLink className="size-3.5" aria-hidden />
              </a>
              <span>{kayitMetni(k)}</span>
              <Durum k={k} />
            </Card>
          </li>
        ))}
      </ul>
      <div className="hidden overflow-x-auto rounded-kart border border-cizgi bg-kart lg:block">
        <table className="w-full text-sm">
          <thead className="border-b border-cizgi">
            <tr>
              <th className={TH}>Zaman</th><th className={TH}>Arama</th><th className={TH}>Kaynak</th><th className={TH}>Sonuç</th>
              <th className={TH}>Sitedeki toplam</th><th className={TH}>Filtre dışı</th><th className={TH}>Durum</th>
            </tr>
          </thead>
          <tbody>
            {kayitlar.map((k) => (
              <tr key={k.id} className="border-b border-cizgi last:border-0">
                <td className="rakam px-3 py-2.5 whitespace-nowrap">{tarihSaat(k.zaman)}</td>
                <td className="px-3">{k.arama_adi}</td>
                <td className="px-3">
                  <a href={k.sayfa_url} target="_blank" rel="noreferrer" className="text-plaka hover:underline">
                    {k.kaynak}{k.sayfa_no != null && `, s. ${k.sayfa_no}`}
                  </a>
                </td>
                <td className="px-3">{kayitMetni(k)}</td>
                <td className="rakam px-3">{sayi(k.site_toplam)}</td>
                <td className="rakam px-3">{k.filtre_disi}</td>
                <td className="px-3"><Durum k={k} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
