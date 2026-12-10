"use client";

import { useQuery } from "@tanstack/react-query";
import { modelleriGetir, piyasaGetir } from "./api";

export const useModeller = () => useQuery({ queryKey: ["piyasa", "modeller"], queryFn: modelleriGetir });
export const usePiyasa = (anahtar: string) =>
  useQuery({ queryKey: ["piyasa", anahtar], queryFn: () => piyasaGetir(anahtar), enabled: !!anahtar });
