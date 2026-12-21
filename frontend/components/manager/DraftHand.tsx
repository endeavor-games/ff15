"use client";

import React from "react";
import { Card, Role } from "@/lib/types";
import { PlayerCard } from "./PlayerCard";

export interface DraftHandProps {
  hand: Card[];
  onPickCard: (playerSeasonId: number) => void;
  onHoverRole: (role: Role | null) => void;
  isPicking?: boolean;
  disabled?: boolean;
}

export function DraftHand({
  hand,
  onPickCard,
  onHoverRole,
  isPicking = false,
  disabled = false,
}: DraftHandProps) {
  const isInteractionDisabled = disabled || isPicking;

  return (
    <section
      aria-label="Mão de cartas do draft"
      className="w-full lol-frame border-2 border-lol-gold-500/70 rounded-2xl p-4 sm:p-6 shadow-2xl relative overflow-hidden transition-all"
    >
      {/* Filigree corner brackets */}
      <div className="lol-corner-tl" />
      <div className="lol-corner-tr" />
      <div className="lol-corner-bl" />
      <div className="lol-corner-br" />

      {/* Header */}
      <div className="relative z-10 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-4 pb-3 border-b border-lol-gold-500/30">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-lg sm:text-xl font-cinzel font-bold text-lol-gold flex items-center gap-2 uppercase tracking-wider">
              <svg
                className="w-5 h-5 text-lol-gold-300"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <rect x="2" y="7" width="20" height="14" rx="2" ry="2" />
                <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" />
              </svg>
              <span>Cartas Ofertadas na Rodada</span>
            </h2>
            <span className="px-2.5 py-0.5 rounded-md text-xs font-cinzel font-bold bg-lol-gold-500/20 text-lol-gold-200 border border-lol-gold-400/40">
              {hand.length} {hand.length === 1 ? "opção" : "opções"}
            </span>
          </div>
          <p className="text-xs sm:text-sm font-cinzel text-lol-gold-300/70 mt-1 tracking-wide">
            Passe o mouse para visualizar a rota no Summoner&apos;s Rift; selecione um pro-player para assinar o contrato.
          </p>
        </div>

        {/* Picking status badge */}
        {isPicking && (
          <div
            role="status"
            className="self-start sm:self-auto flex items-center space-x-2 px-3 py-1 rounded-full text-xs font-cinzel font-bold tracking-wider bg-lol-cyan-900/90 border border-lol-cyan-400/70 text-lol-cyan-100 shadow-[0_0_15px_rgba(10,200,185,0.4)] animate-pulse"
          >
            <svg
              className="animate-spin -ml-1 mr-1 h-3.5 w-3.5 text-lol-cyan-300"
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              />
            </svg>
            <span>Assinando contrato...</span>
          </div>
        )}
      </div>

      {/* Cards Row */}
      {hand.length === 0 ? (
        <div className="relative z-10 py-12 flex flex-col items-center justify-center text-center">
          <div className="w-12 h-12 rounded-full bg-lol-stone-800/80 border border-lol-gold-500/40 flex items-center justify-center text-lol-gold-300 mb-3 shadow-[0_0_12px_rgba(200,170,110,0.2)]">
            <svg
              className="w-6 h-6"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M20 12H4M12 4v16"
              />
            </svg>
          </div>
          <p className="text-sm font-cinzel font-bold text-lol-gold-100 uppercase tracking-wider">
            Nenhuma carta ofertada no momento.
          </p>
          <p className="text-xs font-cinzel text-lol-gold-300/70 mt-1">
            Re-role a mão se tiver créditos restantes ou avance a rodada.
          </p>
        </div>
      ) : (
        <div className="relative z-10 flex flex-wrap items-stretch justify-center gap-4 sm:gap-6 py-2 overflow-x-auto">
          {hand.map((card) => (
            <div key={card.player_season_id} className="w-[180px]">
              <PlayerCard
                card={card}
                onPick={() => onPickCard(card.player_season_id)}
                onAim={(aimed) => onHoverRole(aimed ? card.role : null)}
                disabled={isInteractionDisabled}
              />
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default DraftHand;
