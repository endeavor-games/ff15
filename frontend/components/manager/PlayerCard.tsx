"use client";

import React from "react";
import { Card, Role } from "@/lib/types";

export interface PlayerCardProps {
  card: Card;
  size?: "compact" | "normal" | "large";
  onPick?: () => void;
  onHover?: (hovering: boolean) => void;
  disabled?: boolean;
  selected?: boolean;
  highlighted?: boolean;
}

export type CardTier = "legendary" | "rare" | "common";

export function getCardTier(overall: number): CardTier {
  if (overall >= 85) return "legendary";
  if (overall >= 75) return "rare";
  return "common";
}

export const ROLE_ACRONYMS: Record<Role, string> = {
  TOP: "TOP",
  JUNGLE: "JNG",
  MID: "MID",
  ADC: "ADC",
  SUPPORT: "SUP",
};

export const ROLE_LABELS: Record<Role, string> = {
  TOP: "Topo",
  JUNGLE: "Selva",
  MID: "Meio",
  ADC: "Atirador",
  SUPPORT: "Suporte",
};

export function RoleIcon({
  role,
  className = "w-3.5 h-3.5",
}: {
  role: Role;
  className?: string;
}) {
  switch (role) {
    case "TOP":
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M14.5 17.5L3 6V3h3l11.5 11.5" />
          <path d="M13 19l6-6" />
          <path d="M16 16l4 4" />
          <path d="M19 21l2-2" />
        </svg>
      );
    case "JUNGLE":
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M12 2L6 8h3l-4 6h4l-5 6h16l-5-6h4l-4-6h3z" />
          <line x1="12" y1="20" x2="12" y2="22" />
        </svg>
      );
    case "MID":
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <polygon points="12 2 21 12 12 22 3 12" />
          <circle cx="12" cy="12" r="3" />
        </svg>
      );
    case "ADC":
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="8" />
          <line x1="12" y1="2" x2="12" y2="6" />
          <line x1="12" y1="18" x2="12" y2="22" />
          <line x1="2" y1="12" x2="6" y2="12" />
          <line x1="18" y1="12" x2="22" y2="12" />
        </svg>
      );
    case "SUPPORT":
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          <path d="M12 8v8" />
          <path d="M8 12h8" />
        </svg>
      );
  }
}

interface TierVisuals {
  tier: CardTier;
  label: string;
  cardClasses: string;
  badgeClasses: string;
  overallGlow: string;
  buttonClass: string;
  glowRing: string;
  crestIcon: string;
}

const TIER_CONFIG: Record<CardTier, TierVisuals> = {
  legendary: {
    tier: "legendary",
    label: "Lendário",
    cardClasses:
      "border-2 border-lol-gold-300/90 shadow-[0_0_18px_rgba(200,170,110,0.35),inset_0_0_15px_rgba(0,0,0,0.8)] bg-gradient-to-b from-lol-stone-700 via-lol-stone-850 to-lol-stone-950",
    badgeClasses:
      "border-lol-gold-300/80 bg-gradient-to-r from-lol-gold-600/50 to-lol-gold-500/30 text-lol-gold-100 shadow-[0_0_8px_rgba(200,170,110,0.3)]",
    overallGlow: "text-lol-gold drop-shadow-[0_0_10px_rgba(200,170,110,0.7)]",
    buttonClass: "lol-btn-gold",
    glowRing: "ring-2 ring-lol-gold-300 shadow-[0_0_20px_rgba(200,170,110,0.6)]",
    crestIcon: "✦",
  },
  rare: {
    tier: "rare",
    label: "Raro",
    cardClasses:
      "border-2 border-lol-cyan-300/90 shadow-[0_0_18px_rgba(10,200,185,0.35),inset_0_0_15px_rgba(0,0,0,0.8)] bg-gradient-to-b from-lol-cyan-900/60 via-lol-stone-850 to-lol-stone-950",
    badgeClasses:
      "border-lol-cyan-300/80 bg-gradient-to-r from-lol-cyan-700/50 to-lol-cyan-500/30 text-lol-cyan-100 shadow-[0_0_8px_rgba(10,200,185,0.3)]",
    overallGlow: "text-lol-cyan drop-shadow-[0_0_10px_rgba(10,200,185,0.7)]",
    buttonClass: "lol-btn-cyan",
    glowRing: "ring-2 ring-lol-cyan-300 shadow-[0_0_20px_rgba(10,200,185,0.6)]",
    crestIcon: "◆",
  },
  common: {
    tier: "common",
    label: "Promissor",
    cardClasses:
      "border-2 border-lol-gold-600/70 shadow-[0_0_12px_rgba(0,0,0,0.7),inset_0_0_15px_rgba(0,0,0,0.85)] bg-gradient-to-b from-lol-stone-800 via-lol-stone-850 to-lol-stone-950",
    badgeClasses: "border-lol-gold-600/60 bg-lol-stone-800/80 text-lol-gold-200/90",
    overallGlow: "text-lol-gold-100",
    buttonClass: "lol-btn-primary",
    glowRing: "ring-2 ring-lol-gold-500",
    crestIcon: "•",
  },
};

export function PlayerCard({
  card,
  size = "normal",
  onPick,
  onHover,
  disabled = false,
  selected = false,
  highlighted = false,
}: PlayerCardProps) {
  const tier = getCardTier(card.overall);
  const tierConfig = TIER_CONFIG[tier];

  // Compact size: used for Summoner's Rift tactical pedestals
  if (size === "compact") {
    return (
      <div
        onMouseEnter={() => onHover?.(true)}
        onMouseLeave={() => onHover?.(false)}
        className={`relative w-24 sm:w-28 p-2 rounded-lg border backdrop-blur-md transition-all duration-200 select-none ${
          tierConfig.cardClasses
        } ${highlighted ? `${tierConfig.glowRing} scale-105` : ""} ${
          selected ? "ring-2 ring-lol-gold-300" : ""
        } ${
          disabled
            ? "opacity-50 grayscale cursor-not-allowed"
            : "hover:scale-105 shadow-lg cursor-pointer"
        }`}
      >
        {/* Ornate corner brackets */}
        <div className="lol-corner-tl" />
        <div className="lol-corner-tr" />
        <div className="lol-corner-bl" />
        <div className="lol-corner-br" />

        {/* Top: Role Badge & Overall */}
        <div className="flex items-center justify-between w-full mb-1">
          <span
            className={`inline-flex items-center space-x-1 px-1.5 py-0.5 rounded text-[9px] font-cinzel font-bold border ${tierConfig.badgeClasses}`}
          >
            <RoleIcon role={card.role} className="w-2.5 h-2.5 text-lol-gold-300" />
            <span>{ROLE_ACRONYMS[card.role]}</span>
          </span>
          <span
            className={`text-xs sm:text-sm font-cinzel font-black tracking-tight ${tierConfig.overallGlow}`}
          >
            {Math.round(card.overall)}
          </span>
        </div>

        {/* Center: Handle */}
        <div
          className="w-full text-center font-cinzel font-bold text-[11px] sm:text-xs text-lol-gold-100 truncate leading-tight uppercase drop-shadow-[0_1px_2px_rgba(0,0,0,0.8)]"
          title={card.handle}
        >
          {card.handle}
        </div>

        {/* Bottom: Team */}
        <div
          className="w-full text-center text-[9px] font-medium text-lol-gold-300/80 truncate mt-0.5"
          title={card.team_name}
        >
          {card.team_name}
        </div>
      </div>
    );
  }

  // Normal and Large sizes: used for DraftHand, card pools and inspectors
  const isLarge = size === "large";

  return (
    <div
      onMouseEnter={() => onHover?.(true)}
      onMouseLeave={() => onHover?.(false)}
      className={`relative flex flex-col justify-between rounded-xl transition-all duration-300 select-none overflow-hidden ${
        tierConfig.cardClasses
      } ${
        highlighted ? `${tierConfig.glowRing} scale-[1.02]` : ""
      } ${selected ? "ring-2 ring-lol-gold-300" : ""} ${
        disabled
          ? "opacity-50 grayscale cursor-not-allowed"
          : "hover:scale-[1.02] hover:shadow-[0_0_25px_rgba(200,170,110,0.4)]"
      } ${
        isLarge
          ? "w-64 sm:w-72 min-h-[320px] p-5"
          : "w-44 sm:w-48 min-h-[260px] p-3.5"
      }`}
    >
      {/* Antique filigree corner brackets */}
      <div className="lol-corner-tl" />
      <div className="lol-corner-tr" />
      <div className="lol-corner-bl" />
      <div className="lol-corner-br" />

      {/* Inner fine border line */}
      <div className="absolute inset-1 rounded-lg border border-lol-gold-500/20 pointer-events-none" />

      {/* Top Header: Role Badge + Tier Name + Overall Score */}
      <div className="relative z-10">
        <div className="flex items-start justify-between gap-2">
          <div className="flex flex-col space-y-1">
            <div
              className={`inline-flex items-center space-x-1.5 px-2 py-0.5 rounded text-xs font-cinzel font-bold border tracking-wider uppercase ${tierConfig.badgeClasses}`}
            >
              <RoleIcon role={card.role} className="w-3.5 h-3.5 text-lol-gold-300" />
              <span>{ROLE_ACRONYMS[card.role]}</span>
            </div>
            <span className="text-[10px] font-cinzel font-semibold text-lol-gold-300/80 tracking-widest uppercase flex items-center gap-1">
              <span>{tierConfig.crestIcon}</span>
              <span>{tierConfig.label}</span>
            </span>
          </div>

          <div className="flex flex-col items-end">
            <span className="text-[9px] uppercase font-cinzel font-bold text-lol-gold-300/70 tracking-widest">
              OVERALL
            </span>
            <span
              className={`text-2xl sm:text-3xl font-cinzel font-black tracking-tight leading-none ${tierConfig.overallGlow}`}
            >
              {Math.round(card.overall)}
            </span>
          </div>
        </div>

        {/* Player Identity: Handle & Team */}
        <div className="my-3 space-y-0.5">
          <div
            className="text-base sm:text-lg font-cinzel font-bold text-lol-gold-100 truncate tracking-wide uppercase drop-shadow-[0_2px_4px_rgba(0,0,0,0.9)]"
            title={card.handle}
          >
            {card.handle}
          </div>
          <div
            className="text-xs font-medium text-lol-gold-300/80 truncate tracking-wider"
            title={card.team_name}
          >
            {card.team_name}
          </div>
        </div>
      </div>

      {/* Bottom Section: Details + Interactive Pick Action */}
      <div className="relative z-10 pt-2.5 border-t border-lol-gold-500/30 space-y-2.5">
        {/* Card Metadata: Season Year, Split, Region Code */}
        <div className="flex items-center justify-between text-[11px] font-cinzel text-lol-gold-300/70">
          <span className="truncate">
            {card.season_year} {card.season_split}
          </span>
          <span className="px-1.5 py-0.5 rounded bg-lol-stone-900 border border-lol-gold-500/40 font-mono font-bold text-[10px] text-lol-gold-200 tracking-wider">
            {card.region_code}
          </span>
        </div>

        {/* Extended detail for Large variant */}
        {isLarge && card.cohort_size > 0 && (
          <div className="text-[10px] font-cinzel text-lol-gold-300/70">
            Amostra:{" "}
            <span className="text-lol-gold-100 font-mono font-semibold">
              {card.cohort_size}
            </span>{" "}
            jogadores avaliados
          </div>
        )}

        {/* Interactive Pick Action */}
        {onPick && !disabled && (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onPick();
            }}
            className={`w-full py-2 px-3 rounded-lg font-cinzel font-bold text-xs uppercase tracking-widest transition-all duration-200 flex items-center justify-center space-x-1.5 focus:outline-none focus-visible:ring-2 focus-visible:ring-lol-gold-300 cursor-pointer ${tierConfig.buttonClass}`}
          >
            <span>Escolher</span>
            <svg
              className="w-3.5 h-3.5"
              viewBox="0 0 20 20"
              fill="currentColor"
              aria-hidden="true"
            >
              <path
                fillRule="evenodd"
                d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        )}
      </div>
    </div>
  );
}

export default PlayerCard;
