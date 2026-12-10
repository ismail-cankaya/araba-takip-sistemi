"use client";

import { useMutation } from "@tanstack/react-query";
import { saticiHesapla } from "./api";

export const useSaticiHesapla = () => useMutation({ mutationFn: saticiHesapla });
