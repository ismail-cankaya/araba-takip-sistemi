"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ozetleriGetir, ozetOlustur } from "./api";
import type { GunlukOzet } from "./types";

export const useOzetler = () => useQuery({ queryKey: ["ozetler"], queryFn: ozetleriGetir });
export function useOzetOlustur() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ozetOlustur,
    onSuccess: (yeni) => qc.setQueryData<GunlukOzet[]>(["ozetler"], (eski) => [yeni, ...(eski ?? []).filter((o) => o.tarih !== yeni.tarih)]),
  });
}
