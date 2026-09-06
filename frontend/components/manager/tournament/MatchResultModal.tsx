"use client";

import React, { useEffect, useState } from "react";
import { TournamentMatch, GameNarrative } from "@/lib/types";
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
  const [activeGameIndex, setActiveGameIndex] = useState<number>(0);

  const resolvedUserTeamId =
    userTeamId ??
    Number(
      Object.entries(teamsById).find(([, t]) => t.is_user)?.[0] ?? Number.NaN
    );

  const games: GameNarrative[] = match?.games_narrative ?? [];
  const hasGames = games.length > 0;
  // Total tabs: Games 0..N-1, and summary tab at index N
  const totalTabs = hasGames ? games.length + 1 : 1;
  const summaryTabIndex = hasGames ? games.length : 0;
  const isSummaryTab = activeGameIndex === summaryTabIndex;

  useEffect(() => {
    setActiveGameIndex(0);
  }, [match?.id, match?.team_a_id, match?.team_b_id]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      } else if (e.key === "ArrowLeft") {
        setActiveGameIndex((prev) => Math.max(0, prev - 1));
      } else if (e.key === "ArrowRight") {
        setActiveGameIndex((prev) => Math.min(totalTabs - 1, prev + 1));
      }
    };
    window.addEventListener("keydown", handleKeyDown);

    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = prevOverflow;
    };
  }, [onClose, totalTabs]);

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
  const winnerName = match.winner_id === match.team_a_id ? teamA.name : teamB.name;

  const formatSynergy = (chem: number | undefined): number => {
    if (chem === undefined) return 50;
    if (chem > 1 || chem < -1) return Math.round(chem);
    return Math.max(25, Math.min(100, Math.round(50 + chem * 1000)));
  };

  const activeGame = hasGames && !isSummaryTab ? games[activeGameIndex] : null;

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-md animate-in fade-in duration-200"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-2xl max-h-[92vh] flex flex-col lol-frame bg-lol-stone-900 border-2 border-lol-gold-500 rounded-2xl shadow-[0_0_50px_rgba(0,0,0,0.95)] overflow-hidden relative"
      >
        {/* Banner Hero */}
        <div
          className={`py-4 px-6 text-center relative flex-shrink-0 border-b ${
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
              <div className="space-y-0.5">
                <span className="text-[10px] uppercase font-extrabold tracking-widest text-emerald-400 drop-shadow">
                  Resultado do Confronto
                </span>
                <h2 className="font-cinzel text-2xl sm:text-3xl font-extrabold text-lol-gold-100 tracking-widest drop-shadow-[0_0_20px_rgba(16,185,129,0.5)]">
                  VITÓRIA!
                </h2>
              </div>
            ) : (
              <div className="space-y-0.5">
                <span className="text-[10px] uppercase font-extrabold tracking-widest text-rose-400 drop-shadow">
                  Resultado do Confronto
                </span>
                <h2 className="font-cinzel text-2xl sm:text-3xl font-extrabold text-rose-200 tracking-widest drop-shadow-[0_0_20px_rgba(244,63,94,0.5)]">
                  DERROTA
                </h2>
              </div>
            )
          ) : (
            <div className="space-y-0.5">
              <span className="text-[10px] uppercase font-bold tracking-widest text-slate-400">
                Resumo do Confronto
              </span>
              <h2 className="font-cinzel text-xl sm:text-2xl font-bold text-lol-gold-200 tracking-wider">
                {match.phase} • {match.match_format}
              </h2>
            </div>
          )}
        </div>

        {/* Placar Central da Série (Compacto e Elegante) */}
        <div className="px-5 pt-4 pb-3 flex-shrink-0 bg-lol-stone-950/90 border-b border-lol-stone-800 flex items-center justify-between gap-3">
          {/* Time A */}
          <div className="flex-1 text-center space-y-0.5 min-w-0">
            <div className="flex items-center justify-center gap-1.5 truncate">
              <span
                className={`font-cinzel text-sm sm:text-base font-bold truncate ${
                  match.winner_id === match.team_a_id
                    ? "text-lol-gold-200"
                    : "text-slate-400"
                }`}
              >
                {teamA.name}
              </span>
              {teamA.is_user && (
                <span className="px-1.5 py-0.2 rounded text-[8px] font-extrabold bg-lol-gold-400 text-lol-stone-950 shrink-0">
                  VOCÊ
                </span>
              )}
            </div>
            {teamA.overall !== undefined && (
              <div className="flex items-center justify-center gap-1.5 text-[10px] flex-wrap">
                <span
                  title={tierA ? `Elo: ${tierA.label}` : undefined}
                  className={`px-1.5 py-0.5 rounded font-mono font-bold border ${
                    tierA ? tierA.badgeBorder : "border-lol-gold-500/30"
                  } ${
                    tierA ? tierA.badgeBg : "bg-lol-stone-900/80"
                  } ${
                    tierA ? tierA.badgeText : "text-lol-gold-300"
                  }`}
                >
                  OVR {Math.round(teamA.overall)}
                </span>
                {teamA.chemistry !== undefined && (
                  <span className="px-1.5 py-0.5 rounded font-mono text-lol-cyan-300 bg-lol-cyan-500/20 border border-lol-cyan-500/30">
                    {formatSynergy(teamA.chemistry)}%
                  </span>
                )}
              </div>
            )}
          </div>

          {/* Placar */}
          <div className="flex flex-col items-center px-3 shrink-0">
            <span className="text-[9px] uppercase font-bold text-slate-400 tracking-widest">
              {match.match_format}
            </span>
            <div className="flex items-center gap-2 font-cinzel text-2xl sm:text-3xl font-extrabold">
              <span
                className={
                  match.winner_id === match.team_a_id
                    ? "text-emerald-400"
                    : "text-slate-400"
                }
              >
                {match.score_a}
              </span>
              <span className="text-slate-600 text-xl">-</span>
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
          <div className="flex-1 text-center space-y-0.5 min-w-0">
            <div className="flex items-center justify-center gap-1.5 truncate">
              <span
                className={`font-cinzel text-sm sm:text-base font-bold truncate ${
                  match.winner_id === match.team_b_id
                    ? "text-lol-gold-200"
                    : "text-slate-400"
                }`}
              >
                {teamB.name}
              </span>
              {teamB.is_user && (
                <span className="px-1.5 py-0.2 rounded text-[8px] font-extrabold bg-lol-gold-400 text-lol-stone-950 shrink-0">
                  VOCÊ
                </span>
              )}
            </div>
            {teamB.overall !== undefined && (
              <div className="flex items-center justify-center gap-1.5 text-[10px] flex-wrap">
                <span
                  title={tierB ? `Elo: ${tierB.label}` : undefined}
                  className={`px-1.5 py-0.5 rounded font-mono font-bold border ${
                    tierB ? tierB.badgeBorder : "border-lol-gold-500/30"
                  } ${
                    tierB ? tierB.badgeBg : "bg-lol-stone-900/80"
                  } ${
                    tierB ? tierB.badgeText : "text-lol-gold-300"
                  }`}
                >
                  OVR {Math.round(teamB.overall)}
                </span>
                {teamB.chemistry !== undefined && (
                  <span className="px-1.5 py-0.5 rounded font-mono text-lol-cyan-300 bg-lol-cyan-500/20 border border-lol-cyan-500/30">
                    {formatSynergy(teamB.chemistry)}%
                  </span>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Barra de Abas / Passos do Carrossel */}
        {hasGames && (
          <div className="px-5 pt-3 pb-1 bg-lol-stone-900 border-b border-lol-stone-800 flex items-center gap-1.5 overflow-x-auto shrink-0">
            {games.map((g, idx) => {
              const isSelected = activeGameIndex === idx;
              return (
                <button
                  key={g.game_number}
                  type="button"
                  onClick={() => setActiveGameIndex(idx)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-cinzel font-bold tracking-wider transition-all cursor-pointer whitespace-nowrap ${
                    isSelected
                      ? "bg-lol-gold-500 text-lol-stone-950 shadow-md shadow-lol-gold-500/20"
                      : "bg-lol-stone-850 text-lol-gold-300/70 hover:text-lol-gold-100 hover:bg-lol-stone-800 border border-lol-stone-700/50"
                  }`}
                >
                  Jogo {g.game_number}
                </button>
              );
            })}
            <button
              type="button"
              onClick={() => setActiveGameIndex(summaryTabIndex)}
              className={`px-3 py-1.5 rounded-lg text-xs font-cinzel font-bold tracking-wider transition-all cursor-pointer whitespace-nowrap ${
                isSummaryTab
                  ? "bg-lol-gold-500 text-lol-stone-950 shadow-md shadow-lol-gold-500/20"
                  : "bg-lol-stone-850 text-lol-gold-300/70 hover:text-lol-gold-100 hover:bg-lol-stone-800 border border-lol-stone-700/50"
              }`}
            >
              Resumo da Série
            </button>
          </div>
        )}

        {/* Corpo do Carrossel (Visualização por Jogo com 3 Atos ou Resumo) */}
        <div className="p-5 sm:p-6 overflow-y-auto flex-1 space-y-4">
          {hasGames && !isSummaryTab && activeGame ? (
            <div className="space-y-4 animate-in fade-in duration-200">
              {/* Header do Jogo Ativo */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-lol-stone-950 border border-lol-stone-800 text-xs">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded font-cinzel font-extrabold bg-lol-gold-500/20 border border-lol-gold-400/40 text-lol-gold-200">
                    JOGO {activeGame.game_number}
                  </span>
                  <span className="text-slate-300">
                    Vencedor:{" "}
                    <strong className="text-emerald-400 font-cinzel">
                      {activeGame.winner_name}
                    </strong>
                  </span>
                </div>
                <div className="flex items-center gap-3 text-slate-400 font-mono text-[11px]">
                  <span>⏱️ {activeGame.duration_min} min</span>
                  <span>
                    ⚔️ {activeGame.kills_winner} x {activeGame.kills_loser}
                  </span>
                </div>
              </div>

              {/* Os 3 Atos Estruturados */}
              <div className="space-y-3">
                {activeGame.acts.map((act) => {
                  const isEarly = act.phase === "early";
                  const isMid = act.phase === "mid";
                  const isLate = act.phase === "late";

                  const badgeClass = isEarly
                    ? "border-emerald-500/40 bg-emerald-950/30 text-emerald-300"
                    : isMid
                    ? "border-amber-500/40 bg-amber-950/30 text-amber-300"
                    : "border-lol-gold-500/50 bg-lol-gold-950/30 text-lol-gold-200";

                  const phaseLabel = isEarly
                    ? "Ato 1 • Fase de Rotas"
                    : isMid
                    ? "Ato 2 • Meio de Jogo"
                    : "Ato 3 • Confronto Decisivo";

                  return (
                    <div
                      key={act.phase}
                      className={`p-3.5 rounded-xl border transition-all ${badgeClass}`}
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-[10px] font-cinzel font-bold tracking-widest uppercase opacity-80">
                          {phaseLabel}
                        </span>
                        <span className="text-xs font-semibold text-slate-200">
                          {act.title}
                        </span>
                      </div>
                      <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
                        {act.description}
                      </p>
                    </div>
                  );
                })}
              </div>

              {/* Botões de Navegação Jogo a Jogo */}
              <div className="flex items-center justify-between pt-2">
                <button
                  type="button"
                  disabled={activeGameIndex === 0}
                  onClick={() => setActiveGameIndex((prev) => Math.max(0, prev - 1))}
                  className={`px-3 py-1.5 rounded-lg text-xs font-cinzel font-semibold transition-all cursor-pointer ${
                    activeGameIndex === 0
                      ? "opacity-30 cursor-not-allowed text-slate-600"
                      : "bg-lol-stone-850 hover:bg-lol-stone-800 text-lol-gold-300 border border-lol-stone-700"
                  }`}
                >
                  ← Jogo Anterior
                </button>

                <div className="text-[11px] text-slate-400 font-mono">
                  {activeGameIndex + 1} de {games.length}
                </div>

                <button
                  type="button"
                  onClick={() =>
                    setActiveGameIndex((prev) =>
                      Math.min(summaryTabIndex, prev + 1)
                    )
                  }
                  className="px-3.5 py-1.5 rounded-lg text-xs font-cinzel font-bold bg-lol-gold-500/20 hover:bg-lol-gold-500/30 text-lol-gold-200 border border-lol-gold-500/40 transition-all cursor-pointer"
                >
                  {activeGameIndex === games.length - 1
                    ? "Resumo da Série →"
                    : "Próximo Jogo →"}
                </button>
              </div>
            </div>
          ) : (
            /* Visualização do Resumo da Série ou Fallback Tradicional */
            <div className="space-y-4 animate-in fade-in duration-200">
              {/* Card de Conclusão da Série */}
              <div className="p-4 rounded-xl bg-gradient-to-br from-lol-gold-500/15 via-lol-stone-950 to-lol-stone-900 border border-lol-gold-500/40 text-center space-y-1">
                <span className="text-[10px] uppercase font-cinzel font-bold tracking-widest text-lol-gold-400">
                  Conclusão da Série ({match.match_format})
                </span>
                <h3 className="font-cinzel text-lg sm:text-xl font-extrabold text-lol-gold-100">
                  🏆 {winnerName} Vence a Série!
                </h3>
                <p className="text-xs text-slate-300">
                  Placar final: {match.score_a} - {match.score_b}
                </p>
              </div>

              {/* Feed Narrativo Completo / Fallback */}
              <div className="space-y-2">
                <h4 className="text-xs uppercase font-bold tracking-wider text-lol-gold-300 flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-lol-gold-400" />
                  <span>Destaques Narrativos</span>
                </h4>
                <div className="bg-lol-stone-950 border border-lol-stone-850 rounded-xl p-4 max-h-56 overflow-y-auto space-y-2.5 text-xs text-slate-300 leading-relaxed">
                  {match.narrative_log && match.narrative_log.length > 0 ? (
                    match.narrative_log.map((line, idx) => {
                      const isGameHeader = line.startsWith("Game");
                      const isSeriesSummary = line.startsWith("🏆");

                      if (isGameHeader) {
                        return (
                          <div
                            key={idx}
                            className="font-cinzel font-bold text-lol-gold-200 pt-2 first:pt-0 border-t border-lol-stone-850 first:border-t-0 text-xs tracking-wide"
                          >
                            {line}
                          </div>
                        );
                      }

                      if (isSeriesSummary) {
                        return (
                          <div
                            key={idx}
                            className="p-2 rounded bg-lol-gold-500/10 border border-lol-gold-400/30 text-lol-gold-200 font-cinzel font-bold text-center text-xs"
                          >
                            {line}
                          </div>
                        );
                      }

                      return (
                        <div
                          key={idx}
                          className="pl-2.5 border-l border-lol-gold-500/40 text-slate-300 text-[11px] sm:text-xs"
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

              {/* Botão para voltar a ver os jogos */}
              {hasGames && (
                <div className="flex justify-start">
                  <button
                    type="button"
                    onClick={() => setActiveGameIndex(0)}
                    className="px-3 py-1.5 rounded-lg text-xs font-cinzel text-lol-gold-300 hover:bg-lol-stone-850 border border-lol-stone-700 transition-all cursor-pointer"
                  >
                    ← Revisar a partir do Jogo 1
                  </button>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Rodapé Fixo com Botão Continuar */}
        <div className="p-4 border-t border-lol-gold-500/30 bg-lol-stone-950/90 flex justify-end flex-shrink-0">
          <button
            type="button"
            onClick={onClose}
            className="w-full sm:w-auto px-7 py-2.5 rounded-xl font-cinzel font-bold text-sm bg-gradient-to-r from-lol-gold-500 to-lol-gold-400 text-lol-stone-950 hover:brightness-110 active:scale-95 shadow-[0_0_15px_rgba(200,170,110,0.4)] transition-all cursor-pointer"
          >
            Continuar Torneio
          </button>
        </div>
      </div>
    </div>
  );
}

export default MatchResultModal;
