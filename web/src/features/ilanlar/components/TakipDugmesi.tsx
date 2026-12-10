"use client";

import { Star } from "lucide-react";
import { cn } from "@/shared/lib/cn";
import { Button, IconButton } from "@/shared/ui";
import { useIlanGuncelle } from "../hooks";

/** Yıldız: takibe al / çıkar. */
export function TakipDugmesi({ id, takip, metinli }: { id: number; takip: boolean; metinli?: boolean }) {
  const guncelle = useIlanGuncelle();
  const degistir = () => guncelle.mutate({ id, g: { takip: !takip } });
  const yildiz = <Star className={cn(takip && "fill-sinyal text-sinyal-yazi dark:text-sinyal")} aria-hidden />;
  if (metinli) {
    return (
      <Button aria-pressed={takip} onClick={degistir} className="[&_svg]:size-4">
        {yildiz}{takip ? "Takipte" : "Takip et"}
      </Button>
    );
  }
  return <IconButton etiket={takip ? "Takipten çıkar" : "Takip et"} aktif={takip} onClick={degistir}>{yildiz}</IconButton>;
}
