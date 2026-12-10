"use client";

import { useQuery } from "@tanstack/react-query";
import { kayitlariGetir } from "./api";

export const useKayitlar = () => useQuery({ queryKey: ["kayitlar"], queryFn: () => kayitlariGetir(100) });
