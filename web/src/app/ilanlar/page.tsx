import { Suspense } from "react";
import { IlanlarEkrani } from "@/features/ilanlar";

export default function Sayfa() {
  return (
    <Suspense>
      <IlanlarEkrani />
    </Suspense>
  );
}
