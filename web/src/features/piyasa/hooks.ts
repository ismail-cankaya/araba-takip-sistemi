"use client";

import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { firsatlariGetir, markaOzetleriGetir, markalariGetir, modelleriGetir, modelOzetiGetir } from "./api";
import { FIRSAT_SAYFA } from "./types";

export const useModeller = () => useQuery({ queryKey: ["piyasa", "modeller"], queryFn: () => modelleriGetir() });
export const useMarkaOzetleri = () => useQuery({ queryKey: ["piyasa", "marka-ozetleri"], queryFn: markaOzetleriGetir });
export const useMarkalar = () => useQuery({ queryKey: ["piyasa", "markalar"], queryFn: markalariGetir });
export const useMarkaModelleri = (marka: string) =>
  useQuery({ queryKey: ["piyasa", "modeller", marka], queryFn: () => modelleriGetir(marka) });
export const useModelOzeti = (marka: string, model: string) =>
  useQuery({ queryKey: ["piyasa", `${marka}/${model}`], queryFn: () => modelOzetiGetir(marka, model) });
export const useFirsatlar = (marka: string, model: string) =>
  useInfiniteQuery({
    queryKey: ["piyasa", "firsatlar", marka, model],
    queryFn: ({ pageParam }) => firsatlariGetir(marka, model, pageParam),
    initialPageParam: 1,
    getNextPageParam: (son, hepsi) => (hepsi.length * FIRSAT_SAYFA < son.toplam ? hepsi.length + 1 : undefined),
  });
