import type { RiskKaynagi } from "@/features/ilanlar";
import { tl } from "@/shared/lib/bicim";
import { cn } from "@/shared/lib/cn";
import { DURUM_ADI, KAYNAK_ADI, PARCA_ADI } from "@/shared/lib/hasar";
import { Badge, Bolum, type BadgeTon } from "@/shared/ui";
import type { IlanDetay } from "../types";

const SINIF: Record<string, { ad: string; ton: BadgeTon }> = {
  hasarsiz: { ad: "Hasarsız", ton: "dusus" }, boyali: { ad: "Boyalı", ton: "dikkat" },
  degisenli: { ad: "Değişenli", ton: "dikkat" }, agir: { ad: "Ağır hasarlı", ton: "kotu" },
  bilinmiyor: { ad: "Hasarı tam bilinmiyor", ton: "notr" },
};
const GUVEN: Record<string, string> = { yuksek: "güven yüksek", orta: "güven orta", dusuk: "güven düşük", belirsiz: "belirsiz" };
const KULLANIM: Record<string, string> = { taksi: "Taksi çıkması", ticari: "Ticari kullanılmış", kiralik: "Kiralık çıkması",
                                           hususi: "Hususi kullanılmış" };
const NOT: Record<string, string> = { airbag: "Airbag", motor: "Motor", sanzuman: "Şanzıman", km: "Km",
                                      hasar_kaydi: "Hasar kaydı", ekspertiz: "Ekspertiz" };
const kaynak = (k: RiskKaynagi | null) => (k ? KAYNAK_ADI[k] ?? k : "—");

function Satir({ ad, children }: { ad: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5 border-b border-cizgi py-2 last:border-0">
      <dt className="text-sm text-soluk">{ad}</dt>
      <dd className="min-w-0">{children}</dd>
    </div>
  );
}

/** Kaynak kaynak risk profili: hangi bilgi nereden geldi, ne kadar güvenilir, kaynaklar nerede ayrışıyor. */
export function RiskProfiliBolumu({ ilan }: { ilan: IlanDetay }) {
  const r = ilan.risk;
  if (!r) return null;
  const sinif = SINIF[r.sinif] ?? SINIF.bilinmiyor;
  const hasarli = Object.entries(r.parcalar).filter(([, v]) => v.durum && v.durum !== "orijinal");
  const celiskili = Object.entries(r.parcalar).filter(([, v]) => v.celiski);
  return (
    <Bolum baslik="Risk profili"
           aciklama={`Kaynaklar: ${r.kaynaklar.map((k) => kaynak(k)).join(", ") || "yok"}. Kaynaklar ayrışırsa en kötüsü alınır; belge > site > açıklama.`}>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <Badge ton={sinif.ton}>{sinif.ad}</Badge>
        {ilan.risk_rozetleri?.filter((x) => x.tur !== "celiski").map((x) => (
          <Badge key={x.tur} ton={x.ton === "kotu" ? "kotu" : x.ton === "iyi" ? "dusus" : "dikkat"}>{x.metin}</Badge>
        ))}
        <span className="text-sm text-soluk">{r.bilinen_parca}/13 parçanın durumu biliniyor</span>
      </div>
      <dl className="text-[15px]">
        <Satir ad="Boya / değişen">
          {hasarli.length === 0 && r.belirsiz_hasar.length === 0
            ? <span className="text-soluk">{r.sinif === "hasarsiz" ? "Hasarlı parça yok" : "Hasarlı parça bildirilmemiş"}</span> : (
            <ul className="flex flex-col gap-0.5">
              {hasarli.map(([p, v]) => (
                <li key={p}>
                  <span className={cn("font-medium", v.durum === "degisen" && "text-kirmizi")}>{PARCA_ADI[p] ?? p}: {DURUM_ADI[v.durum!]}</span>
                  <span className="text-sm text-soluk"> · {kaynak(v.dayanak)}, {GUVEN[v.guven]}</span>
                </li>
              ))}
              {r.belirsiz_hasar.map((b) => (
                <li key={b.ad}>
                  <span className="font-medium">{b.ad}: {DURUM_ADI[b.durum]}</span>
                  <span className="text-sm text-soluk"> · parça belli değil, {kaynak(b.kaynak)}</span>
                </li>
              ))}
            </ul>
          )}
        </Satir>
        <Satir ad="Tramer">
          {r.tramer.tutar == null ? <span className="text-soluk">Bilinmiyor</span> : (
            <>
              <span className="font-medium">{r.tramer.tutar > 0 ? tl(Math.round(r.tramer.tutar)) : "Kayıt yok"}</span>
              <span className="text-sm text-soluk"> · {kaynak(r.tramer.dayanak)}, {GUVEN[r.tramer.guven]}</span>
            </>
          )}
        </Satir>
        <Satir ad="Ağır hasar">
          {r.agir_hasar.deger == null ? <span className="text-soluk">Bilinmiyor</span>
            : r.agir_hasar.deger ? <span className="font-medium text-kirmizi">Var</span> : "Yok"}
        </Satir>
        <Satir ad="Kullanım">
          {r.kullanim.deger == null ? <span className="text-soluk">Belirtilmemiş</span> : (
            <>
              <span className={cn("font-medium", r.kullanim.deger !== "hususi" && "text-kirmizi")}>{KULLANIM[r.kullanim.deger] ?? r.kullanim.deger}</span>
              {r.kullanim.alinti && <q className="block text-sm text-soluk">{r.kullanim.alinti}</q>}
            </>
          )}
        </Satir>
        {r.notlar.length > 0 && (
          <Satir ad="Notlar">
            <ul className="flex flex-col gap-1">
              {r.notlar.map((n, i) => (
                <li key={i}>
                  <span className={cn("font-medium", n.ton === "kotu" && "text-kirmizi")}>{NOT[n.tur] ?? n.tur}</span>
                  {n.alinti && <q className="block text-sm text-soluk">{n.alinti}</q>}
                </li>
              ))}
            </ul>
          </Satir>
        )}
        {r.celiskiler.length > 0 && (
          <Satir ad="Çelişkiler">
            <ul className="flex flex-col gap-0.5 text-turuncu">
              {r.celiskiler.map((c) => <li key={c}>{c}</li>)}
            </ul>
          </Satir>
        )}
      </dl>
      {celiskili.length > 0 && (
        <p className="mt-2 text-sm text-soluk">Çelişkide aracı görmeden karar vermeyin; ekspertiz raporu isteyin.</p>
      )}
    </Bolum>
  );
}
