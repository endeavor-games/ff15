export type RankedTierId =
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
  IRON: {
    id: "IRON",
    label: "Ferro",
    minOverall: 0,
    maxOverall: 20,
    color: "#5b5a56",
    badgeBg: "bg-[#252525]",
    badgeText: "text-[#a19f99]",
    badgeBorder: "border-[#5b5a56]",
    cardBorder: "border-[#5b5a56]/80",
    cardGlow: "shadow-[0_0_12px_rgba(91,90,86,0.25)]",
    medalBg: "from-[#383734] via-[#222120] to-[#141413]",
    medalText: "text-[#a19f99]",
  },
  BRONZE: {
    id: "BRONZE",
    label: "Bronze",
    minOverall: 21,
    maxOverall: 30,
    color: "#8c513a",
    badgeBg: "bg-[#331c14]",
    badgeText: "text-[#cd7d5d]",
    badgeBorder: "border-[#8c513a]",
    cardBorder: "border-[#8c513a]/80",
    cardGlow: "shadow-[0_0_12px_rgba(140,81,58,0.3)]",
    medalBg: "from-[#8c513a] via-[#593222] to-[#26140c]",
    medalText: "text-[#fed7aa]",
  },
  SILVER: {
    id: "SILVER",
    label: "Prata",
    minOverall: 31,
    maxOverall: 40,
    color: "#80919c",
    badgeBg: "bg-[#1e272e]",
    badgeText: "text-[#b8c7d1]",
    badgeBorder: "border-[#80919c]",
    cardBorder: "border-[#80919c]/80",
    cardGlow: "shadow-[0_0_12px_rgba(128,145,156,0.3)]",
    medalBg: "from-[#80919c] via-[#485460] to-[#1e272e]",
    medalText: "text-[#f1f2f6]",
  },
  GOLD: {
    id: "GOLD",
    label: "Ouro",
    minOverall: 41,
    maxOverall: 50,
    color: "#c8aa6e",
    badgeBg: "bg-[#2a200e]",
    badgeText: "text-[#f0e6d2]",
    badgeBorder: "border-[#c8aa6e]",
    cardBorder: "border-[#c8aa6e]",
    cardGlow: "shadow-[0_0_15px_rgba(200,170,110,0.35)]",
    medalBg: "from-[#f0e6d2] via-[#c8aa6e] to-[#785a28]",
    medalText: "text-[#010a13]",
  },
  PLATINUM: {
    id: "PLATINUM",
    label: "Platina",
    minOverall: 51,
    maxOverall: 60,
    color: "#4e9996",
    badgeBg: "bg-[#0d2a29]",
    badgeText: "text-[#80f5ec]",
    badgeBorder: "border-[#4e9996]",
    cardBorder: "border-[#4e9996]",
    cardGlow: "shadow-[0_0_15px_rgba(78,153,150,0.35)]",
    medalBg: "from-[#80f5ec] via-[#4e9996] to-[#164e4c]",
    medalText: "text-[#010a13]",
  },
  EMERALD: {
    id: "EMERALD",
    label: "Esmeralda",
    minOverall: 61,
    maxOverall: 70,
    color: "#10b981",
    badgeBg: "bg-[#064e3b]/80",
    badgeText: "text-[#6ee7b7]",
    badgeBorder: "border-[#10b981]",
    cardBorder: "border-[#10b981]",
    cardGlow: "shadow-[0_0_16px_rgba(16,185,129,0.4)]",
    medalBg: "from-[#6ee7b7] via-[#10b981] to-[#064e3b]",
    medalText: "text-[#010a13]",
  },
  MASTER: {
    id: "MASTER",
    label: "Mestre",
    minOverall: 71,
    maxOverall: 80,
    color: "#9d4edd",
    badgeBg: "bg-[#3c096c]/80",
    badgeText: "text-[#d8b4fe]",
    badgeBorder: "border-[#9d4edd]",
    cardBorder: "border-[#9d4edd]",
    cardGlow: "shadow-[0_0_18px_rgba(157,78,221,0.45)]",
    medalBg: "from-[#e0aaff] via-[#9d4edd] to-[#3c096c]",
    medalText: "text-[#ffffff]",
  },
  GRANDMASTER: {
    id: "GRANDMASTER",
    label: "Grão-Mestre",
    minOverall: 81,
    maxOverall: 90,
    color: "#e63946",
    badgeBg: "bg-[#540b0e]/80",
    badgeText: "text-[#fca5a5]",
    badgeBorder: "border-[#e63946]",
    cardBorder: "border-[#e63946]",
    cardGlow: "shadow-[0_0_20px_rgba(230,57,70,0.5)]",
    medalBg: "from-[#fca5a5] via-[#e63946] to-[#540b0e]",
    medalText: "text-[#ffffff]",
  },
  CHALLENGER: {
    id: "CHALLENGER",
    label: "Desafiante",
    minOverall: 91,
    maxOverall: 100,
    color: "#0ac8b9",
    badgeBg: "bg-gradient-to-r from-[#0ac8b9]/30 to-[#f0e6d2]/30",
    badgeText: "text-[#f0e6d2]",
    badgeBorder: "border-[#f0e6d2]",
    cardBorder: "border-[#f0e6d2]",
    cardGlow: "shadow-[0_0_24px_rgba(10,200,185,0.6),inset_0_0_12px_rgba(240,230,210,0.3)]",
    medalBg: "from-[#f0e6d2] via-[#0ac8b9] to-[#042838]",
    medalText: "text-[#010a13]",
  },
};

export function getRankedTier(overall: number): RankedTierConfig {
  const rounded = Math.round(overall);
  if (Number.isNaN(rounded) || rounded <= 20) return RANKED_TIERS.IRON;
  if (rounded <= 30) return RANKED_TIERS.BRONZE;
  if (rounded <= 40) return RANKED_TIERS.SILVER;
  if (rounded <= 50) return RANKED_TIERS.GOLD;
  if (rounded <= 60) return RANKED_TIERS.PLATINUM;
  if (rounded <= 70) return RANKED_TIERS.EMERALD;
  if (rounded <= 80) return RANKED_TIERS.MASTER;
  if (rounded <= 90) return RANKED_TIERS.GRANDMASTER;
  return RANKED_TIERS.CHALLENGER;
}
