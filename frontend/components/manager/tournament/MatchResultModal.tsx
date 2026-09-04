"use client";

import React, { useEffect } from "react";
import { TournamentMatch } from "@/lib/types";

export interface MatchResultModalProps {
  match: TournamentMatch | null;
  userTeamId?: number;
  teamsById: Record<number, { name: string; is_user: boolean }>;
  onClose: () => void;
}

export function MatchResultModal({
  match,
  userTeamId = 0,
  teamsById,
  onClose,
}: MatchResultModalProps) {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  if (!match) return null;

  const teamA = teamsById[match.team_a_id] || {
    name: `Time ${match.team_a_id}`,
    is_user: match.team_a_id === userTeamId,
  };
  const teamB = teamsById[match.team_b_id] || {
    name: `Time ${match.team_b_id}`,
    is_user: match.team_b_id === userTeamId,
  };

  const userInMatch = match.team_a_id === userTeamId || match.team_b_id === userTeamId;
  const userWon = userInMatch && match.winner_id === userTeamId;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-in fade-in duration-200">
      <div className="w-full max-w-2xl lol-frame bg-lol-stone-900 border-2 border-lol-gold-500 rounded-2xl shadow-[0_0_50px_rgba(0,0,0,0.9)] overflow-hidden relative">
        {/* Banner Hero */}
        <div
          className={`py-6 px-8 text-center relative overflow-hidden border-b ${
            userInMatch
              ? userWon
                ? "bg-gradient-to-b from-emerald-950/80 to-lol-stone-900 border-emerald-500/40"
                : "bg-gradient-to-b from-rose-950/80 to-lol-stone-900 border-rose-500/40"
              : "bg-gradient-to-b from-lol-stone-800 to-lol-stone-900 border-lol-gold-500/30"
          }`}
        >
          {userInMatch ? (
            userWon ? (
              <div className="space-y-1">
                <span className="text-xs uppercase font-extrabold tracking-widest text-emerald-400 drop-shadow">
                  Resultado da Partida
                </span>
                <h2 className="font-cinzel text-4xl font-extrabold text-lol-gold-100 tracking-widest drop-shadow-[0_0_20px_rgba(16,185,129,0.5)]">
                  VITÓRIA!
                </h2>
              </div>
            ) : (
              <div className="space-y-1">
                <span className="text-xs uppercase font-extrabold tracking-widest text-rose-400 drop-shadow">
                  Resultado da Partida
                </span>
                <h2 className="font-cinzel text-4xl font-extrabold text-rose-200 tracking-widest drop-shadow-[0_0_20px_rgba(244,63,94,0.5)]">
                  DERROTA
                </h2>
              </div>
            )
          ) : (
            <div className="space-y-1">
              <span className="text-xs uppercase font-bold tracking-widest text-slate-400">
                Resumo do Confronto
              </span>
              <h2 className="font-cinzel text-2xl font-bold text-lol-gold-200 tracking-wider">
                {match.phase} • {match.match_format}
              </h2>
            </div>
          )}
        </div>

        {/* Placar Central da Série */}
        <div className="p-6 sm:p-8 space-y-6">
          <div className="flex items-center justify-between gap-4 bg-lol-stone-950/90 border border-lol-gold-500/30 rounded-xl p-5">
            {/* Time A */}
            <div className="flex-1 text-center space-y-1">
              <div className="flex items-center justify-center gap-1.5">
                <span
                  className={`font-cinzel text-lg font-bold truncate ${
                    match.winner_id === match.team_a_id
                      ? "text-lol-gold-200"
                      : "text-slate-400"
                  }`}
                >
                  {teamA.name}
                </span>
                {teamA.is_user && (
                  <span className="px-1 py-0.2 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950">
                    VOCÊ
                  </span>
                )}
              </div>
              <span className="text-xs text-slate-400">
                {match.winner_id === match.team_a_id ? "Vencedor" : "Derrotado"}
              </span>
            </div>

            {/* Placar */}
            <div className="flex flex-col items-center px-4">
              <span className="text-[10px] uppercase font-bold text-slate-400 tracking-widest mb-1">
                {match.match_format}
              </span>
              <div className="flex items-center gap-3 font-cinzel text-3xl font-extrabold">
                <span
                  className={
                    match.winner_id === match.team_a_id
                      ? "text-emerald-400"
                      : "text-slate-400"
                  }
                >
                  {match.score_a}
                </span>
                <span className="text-slate-500 text-xl">-</span>
                <span
                  className={
                    match.winner_id === match.team_b_id
                      ? "text-emerald-400"
                      : "text-slate-400"
                  }
                >
                  {match.score_b}
                </span>
              </div>
            </div>

            {/* Time B */}
            <div className="flex-1 text-center space-y-1">
              <div className="flex items-center justify-center gap-1.5">
                <span
                  className={`font-cinzel text-lg font-bold truncate ${
                    match.winner_id === match.team_b_id
                      ? "text-lol-gold-200"
                      : "text-slate-400"
                  }`}
                >
                  {teamB.name}
                </span>
                {teamB.is_user && (
                  <span className="px-1 py-0.2 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950">
                    VOCÊ
                  </span>
                )}
              </div>
              <span className="text-xs text-slate-400">
                {match.winner_id === match.team_b_id ? "Vencedor" : "Derrotado"}
              </span>
            </div>
          </div>

          {/* Narrative Feed */}
          <div className="space-y-2">
            <h4 className="text-xs uppercase font-bold tracking-wider text-lol-gold-300">
              Feed Narrativo da Partida
            </h4>
            <div className="bg-lol-stone-950 border border-lol-stone-800 rounded-xl p-4 max-h-56 overflow-y-auto space-y-2 text-sm text-slate-300 font-sans leading-relaxed">
              {match.narrative_log && match.narrative_log.length > 0 ? (
                match.narrative_log.map((line, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-2.5 pb-2 border-b border-lol-stone-850/60 last:border-b-0 last:pb-0"
                  >
                    <span className="text-lol-gold-400 mt-0.5">•</span>
                    <span>{line}</span>
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-400 italic">
                  Nenhum registro narrativo disponível para esta partida.
                </p>
              )}
            </div>
          </div>

          {/* Botão de Fechar */}
          <div className="flex justify-end pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-6 py-2.5 rounded-xl font-cinzel font-bold text-sm bg-gradient-to-r from-lol-gold-500 to-lol-gold-400 text-lol-stone-950 hover:brightness-110 active:scale-95 shadow-[0_0_15px_rgba(200,170,110,0.4)] transition-all"
            >
              Continuar Torneio
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
