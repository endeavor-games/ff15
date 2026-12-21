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
  color: string;
  badgeBg: string;
  badgeText: string;
  badgeBorder: string;
  cardBorder: string;
  cardGlow: string;
  medalBg: string;
  medalText: string;
}

export const RANKED_TIERS: Record<RankedTierId, RankedTierConfig> = {
  BLIND: {
    id: "BLIND",
    label: "Às Cegas",
    frame: 9,
    glow: "#8b8f96",
    minOverall: 0,
    maxOverall: 0,
    color: "#78716c",
    badgeBg: "bg-lol-stone-850",
    badgeText: "text-lol-stone-300",
    badgeBorder: "border-lol-stone-600/60",
    cardBorder: "border-lol-stone-600/60",
    cardGlow: "shadow-[0_0_15px_rgba(100,100,100,0.2)]",
    medalBg: "from-lol-stone-700 via-lol-stone-800 to-lol-stone-900",
    medalText: "text-lol-stone-200",
  },
  IRON: {
    id: "IRON",
    label: "Ferro",
    frame: 0,
    glow: "color-mix(in srgb, #4a4845 62%, #a8a59d)",
    minOverall: 0,
    maxOverall: 19,
    color: "#5b5a56",
    badgeBg: "bg-[#252525]",
    badgeText: "text-[#a19f99]",
    badgeBorder: "border-[#5b5a56]/50",
    cardBorder: "border-[#4a4945]/40",
    cardGlow: "shadow-none",
    medalBg: "from-[#383734] via-[#222120] to-[#141413]",
    medalText: "text-[#a19f99]",
  },
  BRONZE: {
    id: "BRONZE",
    label: "Bronze",
    frame: 1,
    glow: "color-mix(in srgb, #6d3521 62%, #d6a084)",
    minOverall: 20,
    maxOverall: 29,
    color: "#8c513a",
    badgeBg: "bg-[#331c14]",
    badgeText: "text-[#cd7d5d]",
    badgeBorder: "border-[#8c513a]/50",
    cardBorder: "border-[#6e3e2c]/40",
    cardGlow: "shadow-none",
    medalBg: "from-[#8c513a] via-[#593222] to-[#26140c]",
    medalText: "text-[#fed7aa]",
  },
  SILVER: {
    id: "SILVER",
    label: "Prata",
    frame: 2,
    glow: "color-mix(in srgb, #526b7c 62%, #dbe3e8)",
    minOverall: 30,
    maxOverall: 39,
    color: "#80919c",
    badgeBg: "bg-[#1e272e]",
    badgeText: "text-[#b8c7d1]",
    badgeBorder: "border-[#80919c]/60",
    cardBorder: "border-[#60707a]/50",
    cardGlow: "shadow-[0_0_2px_rgba(128,145,156,0.12)]",
    medalBg: "from-[#80919c] via-[#485460] to-[#1e272e]",
    medalText: "text-[#f1f2f6]",
  },
  GOLD: {
    id: "GOLD",
    label: "Ouro",
    frame: 3,
    glow: "color-mix(in srgb, #8f6a22 62%, #eedaa6)",
    minOverall: 40,
    maxOverall: 49,
    color: "#c8aa6e",
    badgeBg: "bg-[#2a200e]",
    badgeText: "text-[#f0e6d2]",
    badgeBorder: "border-[#c8aa6e]/70",
    cardBorder: "border-[#8a6e38]/60",
    cardGlow: "shadow-[0_0_4px_rgba(200,170,110,0.15)]",
    medalBg: "from-[#f0e6d2] via-[#c8aa6e] to-[#785a28]",
    medalText: "text-[#010a13]",
  },
  PLATINUM: {
    id: "PLATINUM",
    label: "Platina",
    frame: 4,
    glow: "color-mix(in srgb, #1d7f7a 62%, #b9dfdb)",
    minOverall: 50,
    maxOverall: 59,
    color: "#4e9996",
    badgeBg: "bg-[#0d2a29]",
    badgeText: "text-[#80f5ec]",
    badgeBorder: "border-[#4e9996]/70",
    cardBorder: "border-[#2f6865]/60",
    cardGlow: "shadow-[0_0_5px_rgba(78,153,150,0.18)]",
    medalBg: "from-[#80f5ec] via-[#4e9996] to-[#164e4c]",
    medalText: "text-[#010a13]",
  },
  EMERALD: {
    id: "EMERALD",
    label: "Esmeralda",
    frame: 5,
    glow: "color-mix(in srgb, #0b8a5c 62%, #a9dcc3)",
    minOverall: 60,
    maxOverall: 69,
    color: "#10b981",
    badgeBg: "bg-[#064e3b]/80",
    badgeText: "text-[#6ee7b7]",
    badgeBorder: "border-[#10b981]/70",
    cardBorder: "border-[#0b6e4f]/70",
    cardGlow: "shadow-[0_0_6px_rgba(16,185,129,0.2)]",
    medalBg: "from-[#6ee7b7] via-[#10b981] to-[#064e3b]",
    medalText: "text-[#010a13]",
  },
  MASTER: {
    id: "MASTER",
    label: "Mestre",
    frame: 6,
    glow: "color-mix(in srgb, #7d32c4 62%, #d9c3ec)",
    minOverall: 70,
    maxOverall: 79,
    color: "#a855f7",
    badgeBg: "bg-[#3c096c]/90",
    badgeText: "text-[#e9d5ff]",
    badgeBorder: "border-[#a855f7]",
    cardBorder: "border-[#a855f7]",
    cardGlow: "shadow-[0_0_20px_rgba(168,85,247,0.55),inset_0_0_8px_rgba(168,85,247,0.2)]",
    medalBg: "from-[#f3e8ff] via-[#a855f7] to-[#3b0764]",
    medalText: "text-[#ffffff]",
  },
  GRANDMASTER: {
    id: "GRANDMASTER",
    label: "Grão-Mestre",
    frame: 7,
    glow: "color-mix(in srgb, #bd2226 62%, #eebab0)",
    minOverall: 80,
    maxOverall: 89,
    color: "#ef4444",
    badgeBg: "bg-[#540b0e]/90",
    badgeText: "text-[#fee2e2]",
    badgeBorder: "border-[#ef4444]",
    cardBorder: "border-[#ef4444]",
    cardGlow: "shadow-[0_0_28px_rgba(239,68,68,0.75),0_0_12px_rgba(255,120,120,0.45),inset_0_0_12px_rgba(239,68,68,0.25)]",
    medalBg: "from-[#fee2e2] via-[#ef4444] to-[#450a0a]",
    medalText: "text-[#ffffff]",
  },
  CHALLENGER: {
    id: "CHALLENGER",
    label: "Desafiante",
    frame: 8,
    glow: "color-mix(in srgb, #1fa6d0 62%, #f3e6bd)",
    minOverall: 90,
    maxOverall: 100,
    color: "#00f0ff",
    badgeBg: "bg-gradient-to-r from-[#00f0ff]/40 via-[#f0e6d2]/30 to-[#00f0ff]/40",
    badgeText: "text-[#ffffff]",
    badgeBorder: "border-[#00f0ff]",
    cardBorder: "border-[#00f0ff]",
    cardGlow: "challenger-card-glow",
    medalBg: "from-[#ffffff] via-[#00f0ff] to-[#042838]",
    medalText: "text-[#010a13]",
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
