export type RankedTierId =
  | "BLIND"
  | "IRON"
  | "BRONZE"
  | "SILVER"
  | "GOLD"
  | "PLATINUM"
  | "EMERALD"
  | "MASTER"
  | "GRANDMASTER"
  | "CHALLENGER";

export interface RankedTierConfig {
  id: RankedTierId;
  label: string;
  /** Arquivo da borda em /img/frames. */
  frame: number;
  /** Cor da luz atrás do jogador sem foto. */
  glow: string;
  minOverall: number;
  maxOverall: number;
}

export const RANKED_TIERS: Record<RankedTierId, RankedTierConfig> = {
  BLIND: {
    id: "BLIND",
    label: "Às Cegas",
    frame: 9,
    glow: "#8b8f96",
    minOverall: 0,
    maxOverall: 0,
  },
  IRON: {
    id: "IRON",
    label: "Ferro",
    frame: 0,
    glow: "color-mix(in srgb, #4a4845 62%, #a8a59d)",
    minOverall: 0,
    maxOverall: 19,
  },
  BRONZE: {
    id: "BRONZE",
    label: "Bronze",
    frame: 1,
    glow: "color-mix(in srgb, #6d3521 62%, #d6a084)",
    minOverall: 20,
    maxOverall: 29,
  },
  SILVER: {
    id: "SILVER",
    label: "Prata",
    frame: 2,
    glow: "color-mix(in srgb, #526b7c 62%, #dbe3e8)",
    minOverall: 30,
    maxOverall: 39,
  },
  GOLD: {
    id: "GOLD",
    label: "Ouro",
    frame: 3,
    glow: "color-mix(in srgb, #8f6a22 62%, #eedaa6)",
    minOverall: 40,
    maxOverall: 49,
  },
  PLATINUM: {
    id: "PLATINUM",
    label: "Platina",
    frame: 4,
    glow: "color-mix(in srgb, #1d7f7a 62%, #b9dfdb)",
    minOverall: 50,
    maxOverall: 59,
  },
  EMERALD: {
    id: "EMERALD",
    label: "Esmeralda",
    frame: 5,
    glow: "color-mix(in srgb, #0b8a5c 62%, #a9dcc3)",
    minOverall: 60,
    maxOverall: 69,
  },
  MASTER: {
    id: "MASTER",
    label: "Mestre",
    frame: 6,
    glow: "color-mix(in srgb, #7d32c4 62%, #d9c3ec)",
    minOverall: 70,
    maxOverall: 79,
  },
  GRANDMASTER: {
    id: "GRANDMASTER",
    label: "Grão-Mestre",
    frame: 7,
    glow: "color-mix(in srgb, #bd2226 62%, #eebab0)",
    minOverall: 80,
    maxOverall: 89,
  },
  CHALLENGER: {
    id: "CHALLENGER",
    label: "Desafiante",
    frame: 8,
    glow: "color-mix(in srgb, #1fa6d0 62%, #f3e6bd)",
    minOverall: 90,
    maxOverall: 100,
  },
};

export function getRankedTier(
  overall: number | null | undefined
): RankedTierConfig {
  if (overall === null || overall === undefined || Number.isNaN(overall)) {
    return RANKED_TIERS.BLIND;
  }
  const rounded = Math.round(overall);
  if (rounded < 20) return RANKED_TIERS.IRON;
  if (rounded < 30) return RANKED_TIERS.BRONZE;
  if (rounded < 40) return RANKED_TIERS.SILVER;
  if (rounded < 50) return RANKED_TIERS.GOLD;
  if (rounded < 60) return RANKED_TIERS.PLATINUM;
  if (rounded < 70) return RANKED_TIERS.EMERALD;
  if (rounded < 80) return RANKED_TIERS.MASTER;
  if (rounded < 90) return RANKED_TIERS.GRANDMASTER;
  return RANKED_TIERS.CHALLENGER;
}

/** Nota para mostrar: rivais do modo Desafiante têm bônus e podem passar de 100. */
export function displayRating(overall: number | null | undefined): string {
  if (overall === null || overall === undefined || Number.isNaN(overall)) return "?";
  return String(Math.min(100, Math.max(0, Math.round(overall))));
}
