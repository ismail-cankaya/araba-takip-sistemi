"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { tercihleriGetir, tercihleriSifirla } from "./api";

export const useTercihler = () => useQuery({ queryKey: ["tercihler"], queryFn: tercihleriGetir });
export function useTercihleriSifirla() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: tercihleriSifirla,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["tercihler"] });
      qc.invalidateQueries({ queryKey: ["ilanlar"] });
    },
  });
}
