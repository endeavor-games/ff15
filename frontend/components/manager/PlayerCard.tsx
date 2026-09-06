"use client";

import React from "react";
import { Card, Role } from "@/lib/types";
import { getRankedTier, RankedTierConfig, RankedTierId } from "@/lib/tiers";
import { getCountryFlag } from "@/lib/flags";

export interface PlayerCardProps {
  card: Card;
  size?: "compact" | "normal" | "large";
  onPick?: () => void;
  onHover?: (hovering: boolean) => void;
  disabled?: boolean;
  selected?: boolean;
  highlighted?: boolean;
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

const getPickButtonClass = (tierId: RankedTierId): string => {
  if (tierId === "CHALLENGER" || tierId === "PLATINUM") {
    return "lol-btn-cyan";
  }
  if (tierId === "GRANDMASTER" || tierId === "MASTER" || tierId === "GOLD") {
    return "lol-btn-gold";
  }
  return "lol-btn-primary";
};

export const PlayerCard = React.memo(function PlayerCard({
  card,
  size = "normal",
  onPick,
  onHover,
  disabled = false,
  selected = false,
  highlighted = false,
}: PlayerCardProps) {
  const tier: RankedTierConfig = getRankedTier(card.overall);
  const flag = getCountryFlag(card.country);
  const isChallenger = tier.id === "CHALLENGER";

  // Compact size: used for Summoner's Rift tactical pedestals
  if (size === "compact") {
    return (
      <div
        onMouseEnter={() => onHover?.(true)}
        onMouseLeave={() => onHover?.(false)}
        className={`relative w-24 sm:w-28 p-2 rounded-lg border-2 backdrop-blur-md transition-all duration-200 select-none overflow-hidden bg-gradient-to-b from-lol-stone-800/95 via-lol-stone-900/95 to-lol-stone-950/95 ${
          tier.cardBorder
        } ${tier.cardGlow} ${
          highlighted ? "ring-2 ring-lol-gold-300 scale-105" : ""
        } ${selected ? "ring-2 ring-lol-gold-300" : ""} ${
          disabled
            ? "opacity-50 grayscale cursor-not-allowed"
            : "hover:scale-105 shadow-lg cursor-pointer"
        }`}
      >
        {/* Challenger Holographic Sweep */}
        {isChallenger && <div className="challenger-hologram-sweep" />}

        {/* Filigree corner brackets */}
        <div className={isChallenger ? "challenger-corner-tl" : "lol-corner-tl"} />
        <div className={isChallenger ? "challenger-corner-tr" : "lol-corner-tr"} />
        <div className={isChallenger ? "challenger-corner-bl" : "lol-corner-bl"} />
        <div className={isChallenger ? "challenger-corner-br" : "lol-corner-br"} />

        {/* Top: Role Badge & Overall Medal */}
        <div className="relative z-10 flex items-center justify-between w-full mb-1">
          <span
            className={`inline-flex items-center space-x-0.5 px-1 py-0.5 rounded text-[9px] font-cinzel font-bold border ${tier.badgeBorder} ${tier.badgeBg} ${tier.badgeText}`}
          >
            <RoleIcon role={card.role} className="w-2.5 h-2.5" />
            <span>{ROLE_ACRONYMS[card.role]}</span>
          </span>
          <span
            className={`px-1.5 py-0.5 rounded border border-white/20 text-[10px] sm:text-xs font-cinzel font-black tracking-tight bg-gradient-to-br ${tier.medalBg} ${tier.medalText} ${
              isChallenger ? "shadow-[0_0_8px_rgba(0,240,255,0.7)]" : "shadow-sm"
            }`}
          >
            {Math.round(card.overall)}
          </span>
        </div>

        {/* Center: Flag & Handle */}
        <div
          className="relative z-10 w-full text-center font-cinzel font-bold text-[11px] sm:text-xs text-lol-gold-100 truncate leading-tight uppercase drop-shadow-[0_1px_2px_rgba(0,0,0,0.8)] flex items-center justify-center gap-1 my-0.5"
          title={card.handle}
        >
          <span
            className="text-[10px] shrink-0"
            role="img"
            aria-label={card.country || "País"}
            title={card.country || "País"}
          >
            {flag}
          </span>
          <span className="truncate">{card.handle}</span>
        </div>

        {/* Bottom: Team */}
        <div
          className="relative z-10 w-full text-center text-[9px] font-medium text-lol-gold-300/80 truncate mt-0.5"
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
      className={`group relative flex flex-col justify-between rounded-xl transition-all duration-300 select-none overflow-hidden border-2 bg-gradient-to-b from-lol-stone-800/95 via-lol-stone-900/95 to-lol-stone-950/95 backdrop-blur-md ${
        tier.cardBorder
      } ${tier.cardGlow} ${
        highlighted ? "ring-2 ring-lol-gold-300 scale-[1.02]" : ""
      } ${selected ? "ring-2 ring-lol-gold-300" : ""} ${
        disabled
          ? "opacity-50 grayscale cursor-not-allowed"
          : "hover:scale-[1.02] hover:shadow-[0_0_25px_rgba(200,170,110,0.4)]"
      } ${
        isLarge
          ? "w-60 sm:w-68 min-h-[300px] p-4"
          : "w-44 sm:w-48 min-h-[235px] p-2.5 sm:p-3"
      }`}
    >
      {/* Challenger Holographic Sweep */}
      {isChallenger && <div className="challenger-hologram-sweep" />}

      {/* Antique filigree corner brackets */}
      <div className={isChallenger ? "challenger-corner-tl" : "lol-corner-tl"} />
      <div className={isChallenger ? "challenger-corner-tr" : "lol-corner-tr"} />
      <div className={isChallenger ? "challenger-corner-bl" : "lol-corner-bl"} />
      <div className={isChallenger ? "challenger-corner-br" : "lol-corner-br"} />

      {/* Inner fine border line */}
      <div
        className={`absolute inset-1 rounded-lg pointer-events-none border ${
          isChallenger ? "border-cyan-400/40" : "border-lol-gold-500/20"
        }`}
      />

      {/* Top Header: Role Badge + Ranked Tier Badge + Overall Medal */}
      <div className="relative z-10">
        <div className="flex items-start justify-between gap-1.5">
          <div className="flex flex-col space-y-0.5">
            <div className="flex items-center gap-1 flex-wrap">
              <span
                className={`inline-flex items-center space-x-1 px-1.5 py-0.5 rounded text-[11px] font-cinzel font-bold border tracking-wider uppercase ${tier.badgeBorder} ${tier.badgeBg} ${tier.badgeText}`}
              >
                <RoleIcon role={card.role} className="w-3 h-3" />
                <span>{ROLE_ACRONYMS[card.role]}</span>
              </span>
              <span
                className={`inline-flex items-center px-1.5 py-0.5 rounded text-[9px] font-cinzel font-black border tracking-widest uppercase ${tier.badgeBorder} ${tier.badgeBg} ${tier.badgeText}`}
              >
                {tier.label.toUpperCase()}
              </span>
            </div>
          </div>

          {/* Overall Medal: 3D styled bevel badge */}
          <div
            className={`flex flex-col items-center justify-center px-2 py-0.5 rounded-md border border-white/20 bg-gradient-to-br ${tier.medalBg} ${tier.medalText} ${
              isChallenger
                ? "shadow-[0_4px_12px_rgba(0,0,0,0.8),0_0_15px_rgba(0,240,255,0.7),inset_0_1px_2px_rgba(255,255,255,0.6)] ring-1 ring-cyan-300"
                : "shadow-[0_4px_10px_rgba(0,0,0,0.7),inset_0_1px_1px_rgba(255,255,255,0.4)]"
            }`}
          >
            <span className="text-[7px] sm:text-[8px] uppercase font-cinzel font-black tracking-wider opacity-80 leading-none mb-0.5">
              OVR
            </span>
            <span className="text-lg sm:text-xl font-cinzel font-black tracking-tight leading-none drop-shadow">
              {Math.round(card.overall)}
            </span>
          </div>
        </div>

        {/* Player Identity: Flag + Handle & Team */}
        <div className="my-1.5 space-y-0">
          <div className="flex items-center space-x-1.5 truncate">
            <span
              className="text-sm sm:text-base flex-shrink-0"
              title={card.country || "País"}
              aria-label={card.country || "País"}
            >
              {flag}
            </span>
            <span
              className="text-sm sm:text-base font-cinzel font-bold text-lol-gold-100 truncate tracking-wide uppercase drop-shadow-[0_2px_4px_rgba(0,0,0,0.9)]"
              title={card.handle}
            >
              {card.handle}
            </span>
          </div>
          <div
            className="text-[11px] font-medium text-lol-gold-300/80 truncate tracking-wider"
            title={card.team_name}
          >
            {card.team_name}
          </div>
        </div>
      </div>

      {/* Center Area: Atmospheric Lane/Role Emblem */}
      <div className="relative flex-1 flex flex-col items-center justify-center my-1 py-1 overflow-hidden rounded-lg">
        {/* Radial atmospheric gradient */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            background: `radial-gradient(circle at center, ${tier.color}2e 0%, transparent 70%)`,
          }}
        />

        {/* Role Icon Emblem with Aura Glow */}
        <div
          className="relative z-10 flex items-center justify-center rounded-full border bg-lol-stone-900/70 p-2 sm:p-2.5 backdrop-blur-sm transition-transform duration-300 group-hover:scale-105"
          style={{
            borderColor: `${tier.color}70`,
            boxShadow: `0 0 16px ${tier.color}40, inset 0 0 10px ${tier.color}25`,
          }}
        >
          <RoleIcon
            role={card.role}
            className={isLarge ? "w-8 h-8 text-lol-gold-100" : "w-5 h-5 text-lol-gold-100"}
          />
        </div>

        <span className="relative z-10 mt-1 text-[9px] sm:text-[10px] font-cinzel font-semibold tracking-widest uppercase text-lol-gold-300/80">
          {ROLE_LABELS[card.role]}
        </span>
      </div>

      {/* Bottom Section: Details + Interactive Pick Action */}
      <div className="relative z-10 pt-2 border-t border-lol-gold-500/30 space-y-1.5">
        {/* Card Metadata: Season Year, Split, Region Code */}
        <div className="flex items-center justify-between text-[10px] font-cinzel text-lol-gold-300/70">
          <span className="truncate font-semibold">
            {card.season_year} {card.season_split}
          </span>
          <span className="px-1.5 py-0.5 rounded bg-lol-stone-900 border border-lol-gold-500/40 font-mono font-bold text-[9px] text-lol-gold-200 tracking-wider">
            {card.region_code}
          </span>
        </div>

        {/* Extended detail for Large variant */}
        {isLarge && card.cohort_size > 0 && (
          <div className="text-[9px] font-cinzel text-lol-gold-300/70">
            Amostra:{" "}
            <span className="text-lol-gold-100 font-mono font-semibold">
              {card.cohort_size}
            </span>{" "}
            jogadores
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
            className={`w-full py-1.5 px-2.5 rounded-lg font-cinzel font-bold text-[11px] uppercase tracking-widest transition-all duration-200 flex items-center justify-center space-x-1.5 focus:outline-none focus-visible:ring-2 focus-visible:ring-lol-gold-300 cursor-pointer ${getPickButtonClass(
              tier.id
            )}`}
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
});

export default PlayerCard;
