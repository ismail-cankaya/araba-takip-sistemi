import { Suspense } from "react";
import { PiyasaEkrani } from "@/features/piyasa";

export default function Sayfa() {
  return (
    <Suspense>
      <PiyasaEkrani />
    </Suspense>
  );
}
