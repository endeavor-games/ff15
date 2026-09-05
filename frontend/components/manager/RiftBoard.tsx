"use client";

import React from "react";
import Image from "next/image";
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
    <div className="relative w-full max-w-[650px] aspect-square rounded-2xl overflow-hidden border-2 border-lol-gold-500/70 bg-gradient-to-br from-[#040810] via-[#081220] to-[#03060c] shadow-[0_0_30px_rgba(0,0,0,0.9),inset_0_0_30px_rgba(0,0,0,0.85)] select-none">
      {/* Antique filigree corner accents on the war map */}
      <div className="lol-corner-tl" />
      <div className="lol-corner-tr" />
      <div className="lol-corner-bl" />
      <div className="lol-corner-br" />

      {/* Inner thin golden contour */}
      <div className="absolute inset-1 rounded-xl border border-lol-gold-500/20 pointer-events-none z-10" />

      {/* High-Resolution Summoner's Rift Official Map */}
      <Image
        src="/img/rift.png"
        alt="Summoner's Rift"
        fill
        priority
        className="object-cover pointer-events-none opacity-85 select-none"
      />

      {/* Atmospheric Vignette, Shadow & Contrast Layers */}
      <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-transparent to-black/40 pointer-events-none z-10" />
      <div className="absolute inset-0 shadow-[inset_0_0_80px_rgba(2,6,15,0.95)] pointer-events-none z-10" />

      {/* Subtle Tactical Coordinate Grid Overlay */}
      <div
        className="absolute inset-0 pointer-events-none z-10 opacity-15"
        style={{
          backgroundImage:
            "linear-gradient(to right, rgba(200,170,110,0.3) 1px, transparent 1px), linear-gradient(to bottom, rgba(200,170,110,0.3) 1px, transparent 1px)",
          backgroundSize: "25% 25%",
        }}
      />

      {/* Map Header / Tactical Watermark */}
      <div className="absolute top-3 left-3 pointer-events-none z-10">
        <span className="text-[11px] font-cinzel font-bold tracking-widest text-lol-gold-300 uppercase bg-lol-stone-900/90 px-3 py-1 rounded border border-lol-gold-500/40 shadow-lg">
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
            className={`absolute -translate-x-1/2 -translate-y-1/2 z-20 transition-all duration-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-lol-gold-300 rounded-xl ${
              config.className
            } ${onSlotClick ? "cursor-pointer" : ""}`}
            title={`Posição ${config.label}: ${
              slot.picked
                ? `${slot.picked.handle} (${Math.round(slot.picked.overall)})`
                : "Posição em aberto para contratação"
            }`}
          >
            {isFilled ? (
              <div
                className={`rounded-lg transition-all duration-300 ${
                  isHighlighted
                    ? "ring-2 ring-lol-gold-300 shadow-[0_0_20px_rgba(200,170,110,0.6)] scale-105"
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
                {/* Runic Summoner Recall Circle */}
                <div
                  className={`w-14 h-14 sm:w-16 sm:h-16 rounded-full border-2 flex flex-col items-center justify-center transition-all duration-300 backdrop-blur-md relative ${
                    isHighlighted
                      ? "border-lol-gold-300 text-lol-gold-100 bg-gradient-to-b from-lol-gold-600/50 to-lol-stone-900 ring-2 ring-lol-gold-300 shadow-[0_0_22px_rgba(200,170,110,0.7)] animate-pulse scale-110"
                      : "border-lol-gold-500/50 bg-lol-stone-900/90 text-lol-gold-300/80 hover:border-lol-gold-300 hover:text-lol-gold-100 hover:scale-105 shadow-[inset_0_0_10px_rgba(0,0,0,0.8)]"
                  }`}
                >
                  {/* Concentric inner runic ring */}
                  <div className="absolute inset-1 rounded-full border border-dashed border-lol-gold-500/30 pointer-events-none" />

                  <RoleIcon
                    role={role}
                    className="w-4 h-4 sm:w-5 sm:h-5 mb-0.5 text-lol-gold-300 relative z-10"
                  />
                  <span className="text-[10px] sm:text-xs font-cinzel font-black tracking-widest uppercase relative z-10">
                    {config.acronym}
                  </span>
                </div>

                <span
                  className={`mt-1 text-[9px] font-cinzel font-bold uppercase tracking-widest transition-colors ${
                    isHighlighted
                      ? "text-lol-gold-200"
                      : "text-lol-gold-400/60"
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
