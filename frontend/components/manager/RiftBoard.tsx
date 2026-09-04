"use client";

import React from "react";
import { Slot, Role } from "@/lib/types";
import { PlayerCard, RoleIcon, ROLE_ACRONYMS } from "./PlayerCard";

export interface RiftBoardProps {
  slots: Slot[];
  highlightRole?: Role | null;
  onSlotClick?: (role: Role) => void;
}

const ROLES: Role[] = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];

const PEDESTAL_CONFIG: Record<
  Role,
  { label: string; acronym: string; className: string }
> = {
  TOP: {
    label: "Top Lane",
    acronym: "TOP",
    className: "left-[14%] top-[14%]",
  },
  JUNGLE: {
    label: "Jungle",
    acronym: "JNG",
    className: "left-[32%] top-[34%]",
  },
  MID: {
    label: "Mid Lane",
    acronym: "MID",
    className: "left-[50%] top-[50%]",
  },
  ADC: {
    label: "Bot Carry (ADC)",
    acronym: "ADC",
    className: "left-[74%] top-[82%]",
  },
  SUPPORT: {
    label: "Support",
    acronym: "SUP",
    className: "left-[86%] top-[72%]",
  },
};

export function RiftBoard({
  slots,
  highlightRole = null,
  onSlotClick,
}: RiftBoardProps) {
  return (
    <div className="relative w-full max-w-[650px] aspect-square rounded-2xl overflow-hidden border border-slate-800 bg-gradient-to-br from-[#070b14] via-[#0c1524] to-[#080d18] shadow-2xl select-none">
      {/* Stylized SVG Map in Background */}
      <svg
        className="absolute inset-0 w-full h-full pointer-events-none"
        viewBox="0 0 1000 1000"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <defs>
          {/* Subtle River gradient */}
          <linearGradient id="riverGrad" x1="100%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#1e3a5f" stopOpacity="0.8" />
            <stop offset="50%" stopColor="#0ea5e9" stopOpacity="0.75" />
            <stop offset="100%" stopColor="#1e3a5f" stopOpacity="0.8" />
          </linearGradient>

          {/* Glow filter for River */}
          <filter id="riverGlow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="8" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>

          {/* Baron Purple Glow */}
          <filter id="baronGlow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="6" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>

          {/* Dragon Orange Glow */}
          <filter id="dragonGlow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="6" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* Tactical Grid Overlay */}
        <g opacity="0.12" stroke="#334155" strokeWidth="1" strokeDasharray="6 6">
          <line x1="250" y1="0" x2="250" y2="1000" />
          <line x1="500" y1="0" x2="500" y2="1000" />
          <line x1="750" y1="0" x2="750" y2="1000" />
          <line x1="0" y1="250" x2="1000" y2="250" />
          <line x1="0" y1="500" x2="1000" y2="500" />
          <line x1="0" y1="750" x2="1000" y2="750" />
        </g>

        {/* Jungle Terrain Background Patches */}
        {/* Top Jungle / Upper quadrant */}
        <path
          d="M 220 220 C 330 180 430 230 420 370 C 360 440 250 420 200 320 Z"
          fill="#064e3b"
          opacity="0.2"
        />
        {/* Bot Jungle / Lower quadrant */}
        <path
          d="M 580 630 C 640 560 770 570 800 680 C 800 780 670 820 580 720 Z"
          fill="#064e3b"
          opacity="0.2"
        />

        {/* 1. LANES */}
        {/* Top lane: outer top-left curve */}
        <path
          d="M 120 880 L 140 260 Q 140 140 260 140 L 880 120"
          stroke="#111c2e"
          strokeWidth="38"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M 120 880 L 140 260 Q 140 140 260 140 L 880 120"
          stroke="#1e293b"
          strokeWidth="28"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M 120 880 L 140 260 Q 140 140 260 140 L 880 120"
          stroke="#334155"
          strokeWidth="2"
          strokeDasharray="8 8"
          strokeLinecap="round"
          strokeLinejoin="round"
          opacity="0.7"
        />

        {/* Mid lane: diagonal center */}
        <path
          d="M 120 880 L 880 120"
          stroke="#111c2e"
          strokeWidth="38"
          strokeLinecap="round"
        />
        <path
          d="M 120 880 L 880 120"
          stroke="#1e293b"
          strokeWidth="28"
          strokeLinecap="round"
        />
        <path
          d="M 120 880 L 880 120"
          stroke="#334155"
          strokeWidth="2"
          strokeDasharray="8 8"
          strokeLinecap="round"
          opacity="0.7"
        />

        {/* Bot lane: outer bottom-right curve */}
        <path
          d="M 120 880 L 740 860 Q 860 860 860 740 L 880 120"
          stroke="#111c2e"
          strokeWidth="38"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M 120 880 L 740 860 Q 860 860 860 740 L 880 120"
          stroke="#1e293b"
          strokeWidth="28"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M 120 880 L 740 860 Q 860 860 860 740 L 880 120"
          stroke="#334155"
          strokeWidth="2"
          strokeDasharray="8 8"
          strokeLinecap="round"
          strokeLinejoin="round"
          opacity="0.7"
        />

        {/* 2. RIVER */}
        {/* Diagonal line cutting across from top-right to bottom-left with subtle blue/cyan glow (#1e3a5f, #0ea5e9) */}
        {/* River bed */}
        <path
          d="M 870 130 Q 520 480 130 870"
          stroke="#1e3a5f"
          strokeWidth="32"
          strokeLinecap="round"
          opacity="0.8"
        />
        {/* River radiant water stream with cyan glow */}
        <path
          d="M 870 130 Q 520 480 130 870"
          stroke="#0ea5e9"
          strokeWidth="14"
          strokeLinecap="round"
          opacity="0.6"
          filter="url(#riverGlow)"
        />
        {/* River subtle center current */}
        <path
          d="M 870 130 Q 520 480 130 870"
          stroke="#38bdf8"
          strokeWidth="2"
          strokeDasharray="12 8"
          strokeLinecap="round"
          opacity="0.75"
        />

        {/* 3. JUNGLE OBJECTIVES: Baron Pit & Dragon Pit */}
        {/* Baron Pit Marker (Upper River) */}
        <g transform="translate(680, 310)" filter="url(#baronGlow)">
          <circle cx="0" cy="0" r="16" fill="#581c87" fillOpacity="0.7" stroke="#a855f7" strokeWidth="1.5" />
          <path
            d="M -7 -4 L 0 -10 L 7 -4 L 4 6 L -4 6 Z"
            fill="#c084fc"
          />
          <text
            x="0"
            y="26"
            textAnchor="middle"
            fill="#d8b4fe"
            fontSize="10"
            fontWeight="bold"
            letterSpacing="0.05em"
          >
            BARON
          </text>
        </g>

        {/* Dragon Pit Marker (Lower River) */}
        <g transform="translate(320, 690)" filter="url(#dragonGlow)">
          <circle cx="0" cy="0" r="16" fill="#7c2d12" fillOpacity="0.7" stroke="#f97316" strokeWidth="1.5" />
          <path
            d="M -6 -7 L 0 -2 L 6 -7 L 4 5 L 0 8 L -4 5 Z"
            fill="#fb923c"
          />
          <text
            x="0"
            y="26"
            textAnchor="middle"
            fill="#fdba74"
            fontSize="10"
            fontWeight="bold"
            letterSpacing="0.05em"
          >
            DRAKE
          </text>
        </g>

        {/* 4. BASE MARKERS in opposite corners */}
        {/* Blue Base Marker (Bottom-Left) */}
        <g transform="translate(100, 900)">
          <circle cx="0" cy="0" r="28" fill="#0369a1" fillOpacity="0.25" stroke="#0ea5e9" strokeWidth="1.5" strokeDasharray="4 2" />
          <polygon points="0,-14 12,0 0,14 -12,0" fill="#0284c7" stroke="#38bdf8" strokeWidth="2" />
          <text
            x="0"
            y="38"
            textAnchor="middle"
            fill="#38bdf8"
            fontSize="11"
            fontWeight="bold"
            letterSpacing="0.1em"
          >
            BLUE BASE
          </text>
        </g>

        {/* Red Base Marker (Top-Right) */}
        <g transform="translate(900, 100)">
          <circle cx="0" cy="0" r="28" fill="#be123c" fillOpacity="0.25" stroke="#f43f5e" strokeWidth="1.5" strokeDasharray="4 2" />
          <polygon points="0,-14 12,0 0,14 -12,0" fill="#e11d48" stroke="#fb7185" strokeWidth="2" />
          <text
            x="0"
            y="38"
            textAnchor="middle"
            fill="#fb7185"
            fontSize="11"
            fontWeight="bold"
            letterSpacing="0.1em"
          >
            RED BASE
          </text>
        </g>
      </svg>

      {/* Map Header / Tactical Watermark */}
      <div className="absolute top-3 left-3 pointer-events-none z-0">
        <span className="text-[10px] font-mono font-bold tracking-widest text-slate-500 uppercase bg-slate-900/60 px-2 py-0.5 rounded border border-slate-800/80">
          Summoner&apos;s Rift
        </span>
      </div>

      {/* 5 Tactical Pedestals */}
      {ROLES.map((role) => {
        const config = PEDESTAL_CONFIG[role];
        const slot = slots.find((s) => s.role === role) || {
          role,
          picked: null,
        };
        const isHighlighted = highlightRole === role;
        const isFilled = slot.picked !== null;

        return (
          <div
            key={role}
            role={onSlotClick ? "button" : undefined}
            tabIndex={onSlotClick ? 0 : undefined}
            onClick={() => onSlotClick?.(role)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onSlotClick?.(role);
              }
            }}
            className={`absolute -translate-x-1/2 -translate-y-1/2 z-10 transition-all duration-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 rounded-xl ${
              config.className
            } ${onSlotClick ? "cursor-pointer" : ""}`}
            title={`Posição ${config.label}: ${
              slot.picked
                ? `${slot.picked.handle} (${Math.round(slot.picked.overall)})`
                : "Slot Vago"
            }`}
          >
            {isFilled ? (
              <div
                className={`rounded-lg transition-all duration-300 ${
                  isHighlighted
                    ? "ring-2 ring-amber-400 glow-gold scale-105"
                    : ""
                }`}
              >
                <PlayerCard
                  card={slot.picked!}
                  size="compact"
                  highlighted={isHighlighted}
                />
              </div>
            ) : (
              <div className="flex flex-col items-center">
                <div
                  className={`w-14 h-14 sm:w-16 sm:h-16 rounded-full border-2 border-dashed flex flex-col items-center justify-center transition-all duration-300 backdrop-blur-md ${
                    isHighlighted
                      ? "border-amber-400 text-amber-300 bg-amber-950/70 ring-2 ring-amber-400 glow-gold animate-pulse scale-110"
                      : "border-slate-700 bg-slate-900/80 text-slate-400 hover:border-slate-500 hover:text-slate-200 hover:scale-105"
                  }`}
                >
                  <RoleIcon
                    role={role}
                    className="w-4 h-4 sm:w-5 sm:h-5 mb-0.5"
                  />
                  <span className="text-[10px] sm:text-xs font-black tracking-wider uppercase">
                    {config.acronym}
                  </span>
                </div>
                <span
                  className={`mt-1 text-[9px] font-semibold uppercase tracking-wider transition-colors ${
                    isHighlighted
                      ? "text-amber-300 font-bold"
                      : "text-slate-500"
                  }`}
                >
                  {config.acronym}
                </span>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

export default RiftBoard;
