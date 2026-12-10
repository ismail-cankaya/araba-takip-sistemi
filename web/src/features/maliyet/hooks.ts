"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { maliyetAyarlariGetir, maliyetAyarlariYaz } from "./api";

export const useMaliyetAyarlari = () => useQuery({ queryKey: ["maliyet-ayarlari"], queryFn: maliyetAyarlariGetir });
export function useMaliyetAyarlariKaydet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: maliyetAyarlariYaz,
    onSuccess: (a) => {
      qc.setQueryData(["maliyet-ayarlari"], a);
      qc.invalidateQueries({ queryKey: ["ilanlar"] });
    },
  });
}
