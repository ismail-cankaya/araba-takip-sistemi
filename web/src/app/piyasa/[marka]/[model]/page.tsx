import { Suspense } from "react";
import { ModelOzeti } from "@/features/piyasa";

export default async function Sayfa({ params }: { params: Promise<{ marka: string; model: string }> }) {
  const { marka, model } = await params;
  return (
    <Suspense>
      <ModelOzeti marka={decodeURIComponent(marka)} model={decodeURIComponent(model)} />
    </Suspense>
  );
}
