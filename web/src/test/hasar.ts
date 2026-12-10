import type { HasarOzeti } from "@/shared/lib/hasar";

export const ornekHasar = (d: Partial<HasarOzeti> = {}): HasarOzeti => ({
  parcalar: {}, diger: [], tramer: null, agir_hasar: null, cakismalar: [], kaynaklar: ["site"],
  boyasiz: false, degisensiz: false, ...d,
});
