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
      className="w-full bg-slate-900/80 backdrop-blur border border-slate-800 rounded-2xl p-4 sm:p-6 shadow-xl transition-all"
    >
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-4 pb-3 border-b border-slate-800/80">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-lg sm:text-xl font-bold text-slate-100 flex items-center gap-2">
              <svg
                className="w-5 h-5 text-amber-400"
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
            <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/30">
              {hand.length} {hand.length === 1 ? "opção" : "opções"}
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Passe o mouse para visualizar a posição no Rift; selecione um jogador para preencher a vaga.
          </p>
        </div>

        {/* Picking status badge */}
        {isPicking && (
          <div
            role="status"
            className="self-start sm:self-auto flex items-center space-x-2 px-3 py-1 rounded-full text-xs font-semibold bg-cyan-950/80 border border-cyan-500/50 text-cyan-300 shadow-[0_0_10px_rgba(10,200,185,0.2)] animate-pulse"
          >
            <svg
              className="animate-spin -ml-1 mr-1 h-3.5 w-3.5 text-cyan-300"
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
            <span>Contratando jogador...</span>
          </div>
        )}
      </div>

      {/* Cards Row */}
      {hand.length === 0 ? (
        <div className="py-12 flex flex-col items-center justify-center text-center">
          <div className="w-12 h-12 rounded-full bg-slate-800/80 border border-slate-700 flex items-center justify-center text-slate-400 mb-3">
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
          <p className="text-sm font-medium text-slate-300">
            Nenhuma carta ofertada no momento.
          </p>
          <p className="text-xs text-slate-500 mt-1">
            Re-role a mão se tiver créditos restantes ou avance a rodada.
          </p>
        </div>
      ) : (
        <div className="flex flex-wrap items-stretch justify-center gap-4 sm:gap-6 py-2 overflow-x-auto">
          {hand.map((card) => (
            <PlayerCard
              key={card.player_season_id}
              card={card}
              size="normal"
              onPick={() => onPickCard(card.player_season_id)}
              onHover={(hovering) => onHoverRole(hovering ? card.role : null)}
              disabled={isInteractionDisabled}
            />
          ))}
        </div>
      )}
    </section>
  );
}

export default DraftHand;
