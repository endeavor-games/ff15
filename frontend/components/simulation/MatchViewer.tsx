"use client";

import React, { useState } from "react";
import { SimulatedMatch } from "@/lib/types";

export interface MatchViewerProps {
  match: SimulatedMatch;
  teamAName?: string;
  teamBName?: string;
  teamAId?: number;
  teamBId?: number;
  onNewMatch?: () => void;
}

export function MatchViewer({
  match,
  teamAName,
  teamBName,
  teamAId,
  teamBId,
  onNewMatch,
}: MatchViewerProps) {
  const nameA = teamAName || "Time Azul";
  const nameB = teamBName || "Time Vermelho";

  const isAWinner = match.wins_a > match.wins_b;
  const winnerName = isAWinner ? nameA : nameB;

  // Infer match format (BO1, BO3, BO5)
  const maxWins = Math.max(match.wins_a, match.wins_b);
  const formatLabel = maxWins >= 3 ? "BO5" : maxWins >= 2 ? "BO3" : "BO1";

  // Tab selection: -1 for "All Games / Resumo Geral", or index of game (0, 1, 2...)
  const [selectedGameIdx, setSelectedGameIdx] = useState<number>(-1);

  // Chemistry modifiers formatted
  const formatChem = (val: number) => {
    const pct = (val * 100).toFixed(1);
    return `${val >= 0 ? "+" : ""}${pct}%`;
  };

  // Helper to parse narrative line tags
  const parseNarrativeLine = (line: string) => {
    const isSeries = line.startsWith("Série:");
    const timeMatch = line.match(/~(\d+)min/);
    const time = timeMatch ? `~${timeMatch[1]}min` : null;
    const probMatch = line.match(/\((\d+)%\)/);
    const prob = probMatch ? `${probMatch[1]}% win` : null;

    let eventType: "dominance" | "comeback" | "objectives" | "laning" | "even" | "series" = "even";
    if (isSeries) {
      eventType = "series";
    } else if (line.includes("controlou do início ao fim")) {
      eventType = "dominance";
    } else if (line.includes("virou no teamfight")) {
      eventType = "comeback";
    } else if (line.includes("objetivos")) {
      eventType = "objectives";
    } else if (line.includes("rotas")) {
      eventType = "laning";
    }

    return { isSeries, time, prob, eventType, text: line };
  };

  return (
    <div className="w-full bg-slate-900/90 backdrop-blur-md border border-slate-800 rounded-2xl p-6 sm:p-8 shadow-2xl space-y-8">
      {/* Header Banner with Format & Winner */}
      <div className="relative overflow-hidden rounded-xl bg-gradient-to-r from-slate-950 via-slate-900 to-slate-950 border border-amber-500/30 p-6 sm:p-8 text-center shadow-inner">
        {/* Glow backdrop */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-3/4 h-32 bg-amber-500/10 blur-3xl pointer-events-none rounded-full" />

        <div className="relative z-10 space-y-3">
          {/* Format Badge */}
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-400 text-xs font-mono font-bold tracking-widest uppercase">
            <span>Série {formatLabel}</span>
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
            <span>Seed: {match.seed}</span>
          </div>

          {/* Winner Trophy Banner */}
          <div className="flex items-center justify-center gap-3">
            <svg
              className="w-8 h-8 sm:w-10 sm:h-10 text-amber-400 drop-shadow-[0_0_12px_rgba(251,191,36,0.5)]"
              viewBox="0 0 24 24"
              fill="currentColor"
            >
              <path d="M19 5h-2V3H7v2H5c-1.1 0-2 .9-2 2v1c0 2.55 1.92 4.63 4.39 4.94.63 1.5 1.98 2.63 3.61 2.96V19H7v2h10v-2h-4v-3.1c1.63-.33 2.98-1.46 3.61-2.96C19.08 12.63 21 10.55 21 8V7c0-1.1-.9-2-2-2zM5 8V7h2v3.82C5.84 10.4 5 9.3 5 8zm14 0c0 1.3-.84 2.4-2 2.82V7h2v1z" />
            </svg>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight bg-gradient-to-r from-amber-200 via-amber-400 to-amber-100 bg-clip-text text-transparent">
              Vitória da {winnerName}!
            </h1>
          </div>

          {/* Series Scoreboard */}
          <div className="flex items-center justify-center gap-6 sm:gap-12 pt-2">
            <div className="text-right flex-1">
              <span
                className={`text-lg sm:text-2xl font-bold block truncate ${
                  isAWinner ? "text-amber-300" : "text-slate-400"
                }`}
              >
                {nameA}
              </span>
              <span className="text-xs uppercase tracking-wider text-cyan-400 font-mono">
                Lado Azul (Game 1)
              </span>
            </div>

            <div className="flex items-center gap-3 bg-slate-950/80 px-6 py-2.5 rounded-xl border border-slate-700/80 shadow-inner">
              <span
                className={`text-3xl sm:text-5xl font-black font-mono ${
                  isAWinner ? "text-amber-400" : "text-slate-400"
                }`}
              >
                {match.wins_a}
              </span>
              <span className="text-xl sm:text-2xl font-bold text-slate-600">-</span>
              <span
                className={`text-3xl sm:text-5xl font-black font-mono ${
                  !isAWinner ? "text-amber-400" : "text-slate-400"
                }`}
              >
                {match.wins_b}
              </span>
            </div>

            <div className="text-left flex-1">
              <span
                className={`text-lg sm:text-2xl font-bold block truncate ${
                  !isAWinner ? "text-amber-300" : "text-slate-400"
                }`}
              >
                {nameB}
              </span>
              <span className="text-xs uppercase tracking-wider text-rose-400 font-mono">
                Lado Vermelho (Game 1)
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Chemistry Modifiers Section */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Team A Chemistry */}
        <div className="bg-slate-950/60 border border-cyan-500/20 rounded-xl p-4 flex items-center justify-between">
          <div className="space-y-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-cyan-400" />
              {nameA}
            </span>
            <div className="text-xl font-bold text-slate-100 font-mono">
              {formatChem(match.chemistry_modifier_a)}{" "}
              <span className="text-xs font-normal text-slate-400">de Química</span>
            </div>
          </div>
          <div
            className={`px-2.5 py-1 rounded-lg text-xs font-mono font-bold border ${
              match.chemistry_modifier_a >= 0
                ? "bg-emerald-950/60 text-emerald-300 border-emerald-500/40"
                : "bg-rose-950/60 text-rose-300 border-rose-500/40"
            }`}
          >
            {match.chemistry_modifier_a >= 0 ? "Bônus Ativo" : "Penalidade"}
          </div>
        </div>

        {/* Team B Chemistry */}
        <div className="bg-slate-950/60 border border-rose-500/20 rounded-xl p-4 flex items-center justify-between">
          <div className="space-y-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-rose-400" />
              {nameB}
            </span>
            <div className="text-xl font-bold text-slate-100 font-mono">
              {formatChem(match.chemistry_modifier_b)}{" "}
              <span className="text-xs font-normal text-slate-400">de Química</span>
            </div>
          </div>
          <div
            className={`px-2.5 py-1 rounded-lg text-xs font-mono font-bold border ${
              match.chemistry_modifier_b >= 0
                ? "bg-emerald-950/60 text-emerald-300 border-emerald-500/40"
                : "bg-rose-950/60 text-rose-300 border-rose-500/40"
            }`}
          >
            {match.chemistry_modifier_b >= 0 ? "Bônus Ativo" : "Penalidade"}
          </div>
        </div>
      </div>

      {/* Games Tab Selector */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800 pb-2">
          <h2 className="text-lg font-bold text-slate-200 flex items-center gap-2">
            <svg
              className="w-5 h-5 text-cyan-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
              />
            </svg>
            Detalhamento por Jogo
          </h2>

          {/* Tabs */}
          <div className="flex items-center gap-1.5 overflow-x-auto">
            <button
              onClick={() => setSelectedGameIdx(-1)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                selectedGameIdx === -1
                  ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                  : "bg-slate-800/60 text-slate-400 hover:text-slate-200 hover:bg-slate-800"
              }`}
            >
              Todos ({match.games.length})
            </button>
            {match.games.map((g, idx) => (
              <button
                key={g.game_number}
                onClick={() => setSelectedGameIdx(idx)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  selectedGameIdx === idx
                    ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm"
                    : "bg-slate-800/60 text-slate-400 hover:text-slate-200 hover:bg-slate-800"
                }`}
              >
                Jogo {g.game_number}
              </button>
            ))}
          </div>
        </div>

        {/* Game Cards Display */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {match.games
            .filter((_, idx) => selectedGameIdx === -1 || selectedGameIdx === idx)
            .map((game) => {
              // Game winner and sides
              // In match simulation, n is game_number:
              // blue_side_is_a = (n % 2 === 1)
              const blueIsA = game.game_number % 2 === 1;
              const blueName = blueIsA ? nameA : nameB;
              const redName = blueIsA ? nameB : nameA;

              // winner
              // Check if game.winner_team_season_id matches game.blue_side_team_season_id
              const blueWon =
                game.winner_team_season_id === game.blue_side_team_season_id;
              const gameWinnerName = blueWon ? blueName : redName;

              return (
                <div
                  key={game.game_number}
                  className="bg-slate-950/70 border border-slate-800 hover:border-slate-700 rounded-xl p-5 space-y-4 transition-all"
                >
                  <div className="flex items-center justify-between border-b border-slate-800/80 pb-3">
                    <span className="font-mono font-bold text-sm text-slate-300">
                      Jogo {game.game_number}
                    </span>
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-950/60 text-emerald-300 border border-emerald-500/30">
                      <svg
                        className="w-3.5 h-3.5 text-emerald-400"
                        viewBox="0 0 20 20"
                        fill="currentColor"
                      >
                        <path
                          fillRule="evenodd"
                          d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                          clipRule="evenodd"
                        />
                      </svg>
                      Vitória: {gameWinnerName}
                    </span>
                  </div>

                  <div className="space-y-2 text-xs">
                    {/* Blue Side */}
                    <div
                      className={`flex items-center justify-between p-2 rounded-lg border ${
                        blueWon
                          ? "bg-cyan-950/30 border-cyan-500/40 text-cyan-200"
                          : "bg-slate-900/40 border-slate-800 text-slate-400"
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-sm bg-cyan-400 inline-block shadow-[0_0_8px_rgba(34,211,238,0.5)]" />
                        <span className="font-semibold text-slate-300">Lado Azul</span>
                      </div>
                      <span className="font-mono font-bold">{blueName}</span>
                    </div>

                    {/* Red Side */}
                    <div
                      className={`flex items-center justify-between p-2 rounded-lg border ${
                        !blueWon
                          ? "bg-rose-950/30 border-rose-500/40 text-rose-200"
                          : "bg-slate-900/40 border-slate-800 text-slate-400"
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-sm bg-rose-400 inline-block shadow-[0_0_8px_rgba(251,113,133,0.5)]" />
                        <span className="font-semibold text-slate-300">Lado Vermelho</span>
                      </div>
                      <span className="font-mono font-bold">{redName}</span>
                    </div>
                  </div>
                </div>
              );
            })}
        </div>
      </div>

      {/* Interactive Narrative Log Feed */}
      <div className="space-y-4 pt-2">
        <div className="flex items-center justify-between border-b border-slate-800 pb-2">
          <h2 className="text-lg font-bold text-slate-200 flex items-center gap-2">
            <svg
              className="w-5 h-5 text-amber-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z"
              />
            </svg>
            Feed Narrativo da Partida
          </h2>
          <span className="text-xs text-slate-400 font-mono">
            {match.narrative_log.length} eventos registrados
          </span>
        </div>

        <div className="space-y-3">
          {match.narrative_log.map((logLine, idx) => {
            const { isSeries, time, prob, eventType, text } =
              parseNarrativeLine(logLine);

            if (isSeries) {
              return (
                <div
                  key={idx}
                  className="p-4 rounded-xl bg-gradient-to-r from-amber-950/40 via-slate-900 to-amber-950/40 border border-amber-500/40 flex items-center gap-4 shadow-md"
                >
                  <div className="w-10 h-10 rounded-full bg-amber-500/20 border border-amber-400/60 flex items-center justify-center flex-shrink-0">
                    <svg
                      className="w-5 h-5 text-amber-400"
                      viewBox="0 0 20 20"
                      fill="currentColor"
                    >
                      <path d="M10 2a1 1 0 011 1v1.323l3.954 1.582 1.599-.8a1 1 0 01.894 1.79l-1.233.616 1.738 5.42a1 1 0 01-.285 1.05A3.989 3.989 0 0115 15a3.989 3.989 0 01-2.667-1.019 1 1 0 01-.285-1.05l1.715-5.349L11 6.477V16h2a1 1 0 110 2H7a1 1 0 110-2h2V6.477L6.237 7.582l1.715 5.349a1 1 0 01-.285 1.05A3.989 3.989 0 015 15a3.989 3.989 0 01-2.667-1.019 1 1 0 01-.285-1.05l1.738-5.42-1.233-.617a1 1 0 01.894-1.788l1.599.799L9 4.323V3a1 1 0 011-1z" />
                    </svg>
                  </div>
                  <div className="flex-1">
                    <span className="text-xs font-mono font-bold uppercase tracking-wider text-amber-400 block">
                      Encerramento da Série
                    </span>
                    <p className="text-slate-100 font-semibold text-base">
                      {text}
                    </p>
                  </div>
                </div>
              );
            }

            return (
              <div
                key={idx}
                className="p-4 rounded-xl bg-slate-950/60 border border-slate-800/80 hover:border-slate-700 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors"
              >
                <div className="flex items-start gap-3">
                  {/* Event Icon */}
                  <div
                    className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 border ${
                      eventType === "dominance"
                        ? "bg-cyan-950/60 border-cyan-500/40 text-cyan-300"
                        : eventType === "comeback"
                        ? "bg-amber-950/60 border-amber-500/40 text-amber-300"
                        : eventType === "objectives"
                        ? "bg-purple-950/60 border-purple-500/40 text-purple-300"
                        : eventType === "laning"
                        ? "bg-blue-950/60 border-blue-500/40 text-blue-300"
                        : "bg-slate-800 border-slate-700 text-slate-300"
                    }`}
                  >
                    {eventType === "dominance" && (
                      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                      </svg>
                    )}
                    {eventType === "comeback" && (
                      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                      </svg>
                    )}
                    {eventType === "objectives" && (
                      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                      </svg>
                    )}
                    {eventType === "laning" && (
                      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 10l-2 1m0 0l-2-1m2 1v2.5M20 7l-2 1m2-1l-2-1m2 1v2.5M14 4l-2-1-2 1M4 7l2-1M4 7l2 1M4 7v2.5M12 21l-2-1m2 1l2-1m-2 1v-2.5M6 18l-2-1v-2.5M18 18l2-1v-2.5" />
                      </svg>
                    )}
                    {eventType === "even" && (
                      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    )}
                  </div>

                  {/* Text */}
                  <div className="space-y-0.5">
                    <p className="text-slate-200 text-sm font-medium leading-relaxed">
                      {text}
                    </p>
                  </div>
                </div>

                {/* Badges */}
                <div className="flex items-center gap-2 self-end sm:self-center">
                  {time && (
                    <span className="px-2.5 py-1 rounded-md bg-slate-900 border border-slate-700 text-xs font-mono text-slate-300 flex items-center gap-1">
                      <svg className="w-3 h-3 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      {time}
                    </span>
                  )}
                  {prob && (
                    <span className="px-2.5 py-1 rounded-md bg-amber-950/40 border border-amber-500/30 text-xs font-mono text-amber-300">
                      {prob}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Footer / Reset action */}
      {onNewMatch && (
        <div className="pt-4 border-t border-slate-800 flex justify-center">
          <button
            onClick={onNewMatch}
            className="px-6 py-3 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-400 hover:to-amber-500 text-slate-950 font-bold text-sm uppercase tracking-wider transition-all shadow-lg hover:shadow-amber-500/25 flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Simular Outro Confronto
          </button>
        </div>
      )}
    </div>
  );
}
