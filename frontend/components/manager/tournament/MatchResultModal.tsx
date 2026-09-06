"use client";

import React, { useEffect } from "react";
import { TournamentMatch } from "@/lib/types";
import { getRankedTier } from "@/lib/tiers";

export interface MatchResultTeamInfo {
  name: string;
  is_user: boolean;
  overall?: number;
  chemistry?: number;
}

export interface MatchResultModalProps {
  match: TournamentMatch | null;
  userTeamId?: number;
  teamsById: Record<number, MatchResultTeamInfo>;
  onClose: () => void;
}

export function MatchResultModal({
  match,
  userTeamId,
  teamsById,
  onClose,
}: MatchResultModalProps) {
  // TournamentDashboard não passa userTeamId — sem isso o banner de
  // VITÓRIA/DERROTA nunca acendia (comparava contra o default 0 fixo).
  // teamsById já carrega is_user por time; resolve o id do time do jogador
  // a partir dele quando o caller não informar explicitamente.
  const resolvedUserTeamId =
    userTeamId ??
    Number(
      Object.entries(teamsById).find(([, t]) => t.is_user)?.[0] ?? Number.NaN
    );
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);

    // Bloqueia scroll do body enquanto o modal estiver aberto
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = prevOverflow;
    };
  }, [onClose]);

  if (!match) return null;

  const teamA = teamsById[match.team_a_id] || {
    name: `Time ${match.team_a_id}`,
    is_user: match.team_a_id === resolvedUserTeamId,
  };
  const teamB = teamsById[match.team_b_id] || {
    name: `Time ${match.team_b_id}`,
    is_user: match.team_b_id === resolvedUserTeamId,
  };

  const tierA = typeof teamA?.overall === "number" ? getRankedTier(teamA.overall) : null;
  const tierB = typeof teamB?.overall === "number" ? getRankedTier(teamB.overall) : null;

  const userInMatch =
    match.team_a_id === resolvedUserTeamId || match.team_b_id === resolvedUserTeamId;
  const userWon = userInMatch && match.winner_id === resolvedUserTeamId;

  const formatSynergy = (chem: number | undefined): number => {
    if (chem === undefined) return 50;
    if (chem > 1 || chem < -1) return Math.round(chem);
    return Math.max(25, Math.min(100, Math.round(50 + chem * 1000)));
  };

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-in fade-in duration-200"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-2xl max-h-[90vh] flex flex-col lol-frame bg-lol-stone-900 border-2 border-lol-gold-500 rounded-2xl shadow-[0_0_50px_rgba(0,0,0,0.95)] overflow-hidden relative"
      >
        {/* Banner Hero */}
        <div
          className={`py-5 px-8 text-center relative flex-shrink-0 border-b ${
            userInMatch
              ? userWon
                ? "bg-gradient-to-b from-emerald-950/90 to-lol-stone-900 border-emerald-500/50"
                : "bg-gradient-to-b from-rose-950/90 to-lol-stone-900 border-rose-500/50"
              : "bg-gradient-to-b from-lol-stone-800 to-lol-stone-900 border-lol-gold-500/30"
          }`}
        >
          {/* Botão Fechar X */}
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar modal"
            className="absolute top-4 right-4 w-8 h-8 rounded-full bg-lol-stone-950/60 hover:bg-lol-stone-800 border border-lol-gold-500/40 text-slate-400 hover:text-lol-gold-200 flex items-center justify-center transition-all cursor-pointer z-20 shadow-md text-sm font-bold"
          >
            ✕
          </button>

          {userInMatch ? (
            userWon ? (
              <div className="space-y-1">
                <span className="text-xs uppercase font-extrabold tracking-widest text-emerald-400 drop-shadow">
                  Resultado do Confronto
                </span>
                <h2 className="font-cinzel text-3xl sm:text-4xl font-extrabold text-lol-gold-100 tracking-widest drop-shadow-[0_0_20px_rgba(16,185,129,0.5)]">
                  VITÓRIA!
                </h2>
              </div>
            ) : (
              <div className="space-y-1">
                <span className="text-xs uppercase font-extrabold tracking-widest text-rose-400 drop-shadow">
                  Resultado do Confronto
                </span>
                <h2 className="font-cinzel text-3xl sm:text-4xl font-extrabold text-rose-200 tracking-widest drop-shadow-[0_0_20px_rgba(244,63,94,0.5)]">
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

        {/* Corpo com Scroll */}
        <div className="p-6 sm:p-8 space-y-6 overflow-y-auto flex-1">
          {/* Placar Central da Série */}
          <div className="flex items-center justify-between gap-4 bg-lol-stone-950/90 border border-lol-gold-500/30 rounded-xl p-5 shadow-inner">
            {/* Time A */}
            <div className="flex-1 text-center space-y-1">
              <div className="flex items-center justify-center gap-1.5">
                <span
                  className={`font-cinzel text-base sm:text-lg font-bold truncate ${
                    match.winner_id === match.team_a_id
                      ? "text-lol-gold-200"
                      : "text-slate-400"
                  }`}
                >
                  {teamA.name}
                </span>
                {teamA.is_user && (
                  <span className="px-1.5 py-0.5 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950">
                    VOCÊ
                  </span>
                )}
              </div>
              <span className="text-xs text-slate-400">
                {match.winner_id === match.team_a_id ? "Vencedor" : "Derrotado"}
              </span>
              {teamA.overall !== undefined && (
                <div className="flex items-center justify-center gap-1.5 pt-1 flex-wrap">
                  <span
                    title={tierA ? `Elo: ${tierA.label}` : undefined}
                    className={`text-[10px] px-1.5 py-0.5 rounded font-mono font-bold border ${
                      tierA ? tierA.badgeBorder : "border-lol-gold-500/30"
                    } ${
                      tierA ? tierA.badgeBg : "bg-lol-stone-900/80"
                    } ${
                      tierA ? tierA.badgeText : "text-lol-gold-300"
                    }`}
                  >
                    OVR {Math.round(teamA.overall)}
                  </span>
                  {tierA && (
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded font-cinzel font-bold border uppercase tracking-wider ${tierA.badgeBorder} ${tierA.badgeBg} ${tierA.badgeText}`}
                    >
                      {tierA.label}
                    </span>
                  )}
                  {teamA.chemistry !== undefined && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded font-mono text-lol-cyan-300 bg-lol-cyan-500/20 border border-lol-cyan-500/30">
                      {formatSynergy(teamA.chemistry)}% Sinergia
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* Placar */}
            <div className="flex flex-col items-center px-4">
              <span className="text-[10px] uppercase font-bold text-slate-400 tracking-widest mb-1">
                {match.match_format}
              </span>
              <div className="flex items-center gap-3 font-cinzel text-3xl sm:text-4xl font-extrabold">
                <span
                  className={
                    match.winner_id === match.team_a_id
                      ? "text-emerald-400"
                      : "text-slate-400"
                  }
                >
                  {match.score_a}
                </span>
                <span className="text-slate-600 text-2xl">-</span>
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
                  className={`font-cinzel text-base sm:text-lg font-bold truncate ${
                    match.winner_id === match.team_b_id
                      ? "text-lol-gold-200"
                      : "text-slate-400"
                  }`}
                >
                  {teamB.name}
                </span>
                {teamB.is_user && (
                  <span className="px-1.5 py-0.5 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950">
                    VOCÊ
                  </span>
                )}
              </div>
              <span className="text-xs text-slate-400">
                {match.winner_id === match.team_b_id ? "Vencedor" : "Derrotado"}
              </span>
              {teamB.overall !== undefined && (
                <div className="flex items-center justify-center gap-1.5 pt-1 flex-wrap">
                  <span
                    title={tierB ? `Elo: ${tierB.label}` : undefined}
                    className={`text-[10px] px-1.5 py-0.5 rounded font-mono font-bold border ${
                      tierB ? tierB.badgeBorder : "border-lol-gold-500/30"
                    } ${
                      tierB ? tierB.badgeBg : "bg-lol-stone-900/80"
                    } ${
                      tierB ? tierB.badgeText : "text-lol-gold-300"
                    }`}
                  >
                    OVR {Math.round(teamB.overall)}
                  </span>
                  {tierB && (
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded font-cinzel font-bold border uppercase tracking-wider ${tierB.badgeBorder} ${tierB.badgeBg} ${tierB.badgeText}`}
                    >
                      {tierB.label}
                    </span>
                  )}
                  {teamB.chemistry !== undefined && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded font-mono text-lol-cyan-300 bg-lol-cyan-500/20 border border-lol-cyan-500/30">
                      {formatSynergy(teamB.chemistry)}% Sinergia
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Narrative Feed */}
          <div className="space-y-3">
            <h4 className="text-xs uppercase font-bold tracking-wider text-lol-gold-300 flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-lol-gold-400" />
              <span>Relatório Detalhado da Partida</span>
            </h4>
            <div className="bg-lol-stone-950 border border-lol-stone-800/80 rounded-xl p-4 sm:p-5 max-h-64 overflow-y-auto space-y-3 text-sm text-slate-300 font-sans leading-relaxed shadow-inner">
              {match.narrative_log && match.narrative_log.length > 0 ? (
                match.narrative_log.map((line, idx) => {
                  const isGameHeader = line.startsWith("Game");
                  const isSeriesSummary = line.startsWith("🏆");
                  const isRotas = line.includes("• Rotas");
                  const isObj = line.includes("• Objetivos");
                  const isDesfecho = line.includes("• Desfecho");

                  if (isGameHeader) {
                    return (
                      <div
                        key={idx}
                        className="font-cinzel font-bold text-lol-gold-200 pt-2 first:pt-0 border-t border-lol-stone-850 first:border-t-0 text-sm tracking-wide"
                      >
                        {line}
                      </div>
                    );
                  }

                  if (isSeriesSummary) {
                    return (
                      <div
                        key={idx}
                        className="mt-3 p-3 rounded-lg bg-lol-gold-500/15 border border-lol-gold-400/40 text-lol-gold-100 font-cinzel font-bold text-center text-sm shadow-md"
                      >
                        {line}
                      </div>
                    );
                  }

                  return (
                    <div
                      key={idx}
                      className={`pl-3 border-l-2 text-xs sm:text-sm ${
                        isRotas
                          ? "border-lol-cyan-400/60 text-slate-300"
                          : isObj
                          ? "border-amber-400/60 text-slate-300"
                          : isDesfecho
                          ? "border-lol-gold-400/80 text-lol-gold-100 font-medium"
                          : "border-slate-700 text-slate-300"
                      }`}
                    >
                      {line}
                    </div>
                  );
                })
              ) : (
                <p className="text-xs text-slate-400 italic">
                  Nenhum registro narrativo disponível para esta partida.
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Rodapé Fixo */}
        <div className="p-4 sm:p-5 border-t border-lol-gold-500/30 bg-lol-stone-950/80 flex justify-end flex-shrink-0">
          <button
            type="button"
            onClick={onClose}
            className="w-full sm:w-auto px-8 py-3 rounded-xl font-cinzel font-bold text-sm bg-gradient-to-r from-lol-gold-500 to-lol-gold-400 text-lol-stone-950 hover:brightness-110 active:scale-95 shadow-[0_0_15px_rgba(200,170,110,0.4)] transition-all cursor-pointer"
          >
            Continuar Torneio
          </button>
        </div>
      </div>
    </div>
  );
}
