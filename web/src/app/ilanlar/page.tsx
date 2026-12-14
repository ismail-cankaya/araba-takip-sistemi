import { Suspense } from "react";
import { IlanlarVePiyasa } from "@/features/piyasa";

export default function Sayfa() {
  return (
    <Suspense>
      <IlanlarVePiyasa />
    </Suspense>
  );
}
