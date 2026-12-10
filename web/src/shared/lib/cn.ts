/** Koşullu sınıf adlarını birleştirir: cn("a", koşul && "b"). */
export function cn(...siniflar: (string | false | null | undefined)[]): string {
  return siniflar.filter(Boolean).join(" ");
}
