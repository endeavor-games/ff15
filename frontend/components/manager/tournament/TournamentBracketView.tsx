"use client";

import React from "react";
import { Tournament, TournamentMatch } from "@/lib/types";
import { getRankedTier } from "@/lib/tiers";

export interface TournamentBracketViewProps {
  tournament: Tournament;
  onMatchClick?: (match: TournamentMatch) => void;
}

export function TournamentBracketView({
  tournament,
  onMatchClick,
}: TournamentBracketViewProps) {
  const matches = tournament.state_data.matches || [];
  const championId = tournament.state_data.champion_id;
  const userFinalRank = tournament.state_data.user_final_rank;

  const teamsById = (tournament.state_data.teams || []).reduce<
    Record<
      number,
      {
        name: string;
        is_user: boolean;
        overall: number;
        chemistry: number;
      }
    >
  >((acc, t) => {
    acc[t.id] = {
      name: t.name,
      is_user: t.is_user,
      overall: t.overall,
      chemistry: t.chemistry,
    };
    return acc;
  }, {});

  const qfMatches = matches.filter((m) => m.phase === "QUARTERS");
  const sfMatches = matches.filter((m) => m.phase === "SEMIS");
  const finalsMatches = matches.filter((m) => m.phase === "FINALS");

  const championTeam = championId !== null && championId !== undefined ? teamsById[championId] : null;

  const renderSeriesCard = (match?: TournamentMatch, placeholderSlot?: string) => {
    if (!match) {
      return (
        <div className="h-[116px] flex flex-col justify-center items-center bg-lol-stone-900/60 border border-lol-stone-700/40 rounded-xl p-3 text-center opacity-40">
          <span className="text-xs uppercase font-cinzel text-slate-500 tracking-wider">
            {placeholderSlot || "A Definir"}
          </span>
        </div>
      );
    }

    const teamA = teamsById[match.team_a_id] || {
      name: `Time ${match.team_a_id}`,
      is_user: false,
    };
    const teamB = teamsById[match.team_b_id] || {
      name: `Time ${match.team_b_id}`,
      is_user: false,
    };
    const tierA = typeof teamA?.overall === "number" ? getRankedTier(teamA.overall) : null;
    const tierB = typeof teamB?.overall === "number" ? getRankedTier(teamB.overall) : null;
    const userInMatch = teamA.is_user || teamB.is_user;

    return (
      <div
        onClick={() => match.played && onMatchClick?.(match)}
        className={`h-[116px] flex flex-col justify-between rounded-xl p-3 border transition-all ${
          userInMatch
            ? "bg-lol-gold-500/15 border-lol-gold-400 shadow-[0_0_18px_rgba(200,170,110,0.25)]"
            : "bg-lol-stone-900/90 border-lol-stone-700/70 hover:border-lol-gold-500/40"
        } ${
          match.played
            ? "cursor-pointer hover:scale-[1.02] shadow-md"
            : "opacity-90"
        }`}
      >
        <div className="flex items-center justify-between text-[11px] text-slate-400 pb-1 border-b border-lol-stone-800">
          <span className="font-semibold text-lol-gold-300">
            {match.id} • {match.match_format}
          </span>
          {match.played ? (
            <span className="text-emerald-400 font-medium">Concluída</span>
          ) : (
            <span className="text-slate-400">Aguardando</span>
          )}
        </div>

        <div className="space-y-1.5 my-auto">
          {/* Time A */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 min-w-0">
              <span
                className={`text-xs font-semibold truncate max-w-[125px] ${
                  match.played && match.winner_id === match.team_a_id
                    ? "text-lol-gold-200 font-bold"
                    : match.played
                    ? "text-slate-400"
                    : "text-slate-200"
                }`}
              >
                {teamA.name}
              </span>
              {teamA.overall !== undefined && (
                <span
                  title={tierA ? `Elo: ${tierA.label}` : undefined}
                  className={`text-[10px] px-1 py-0.2 rounded font-mono font-bold border flex-shrink-0 ${
                    tierA ? tierA.badgeBorder : "border-lol-gold-500/30"
                  } ${
                    tierA ? tierA.badgeBg : "bg-lol-stone-900/80"
                  } ${
                    tierA ? tierA.badgeText : "text-lol-gold-300"
                  }`}
                >
                  {Math.round(teamA.overall)}
                </span>
              )}
              {teamA.is_user && (
                <span className="px-1 py-0.2 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950 flex-shrink-0">
                  VOCÊ
                </span>
              )}
            </div>
            <span
              className={`font-cinzel text-sm font-bold px-1.5 rounded ${
                match.played && match.winner_id === match.team_a_id
                  ? "text-emerald-400 bg-emerald-950/40"
                  : "text-slate-400"
              }`}
            >
              {match.played ? match.score_a : "-"}
            </span>
          </div>

          {/* Time B */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 min-w-0">
              <span
                className={`text-xs font-semibold truncate max-w-[125px] ${
                  match.played && match.winner_id === match.team_b_id
                    ? "text-lol-gold-200 font-bold"
                    : match.played
                    ? "text-slate-400"
                    : "text-slate-200"
                }`}
              >
                {teamB.name}
              </span>
              {teamB.overall !== undefined && (
                <span
                  title={tierB ? `Elo: ${tierB.label}` : undefined}
                  className={`text-[10px] px-1 py-0.2 rounded font-mono font-bold border flex-shrink-0 ${
                    tierB ? tierB.badgeBorder : "border-lol-gold-500/30"
                  } ${
                    tierB ? tierB.badgeBg : "bg-lol-stone-900/80"
                  } ${
                    tierB ? tierB.badgeText : "text-lol-gold-300"
                  }`}
                >
                  {Math.round(teamB.overall)}
                </span>
              )}
              {teamB.is_user && (
                <span className="px-1 py-0.2 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950 flex-shrink-0">
                  VOCÊ
                </span>
              )}
            </div>
            <span
              className={`font-cinzel text-sm font-bold px-1.5 rounded ${
                match.played && match.winner_id === match.team_b_id
                  ? "text-emerald-400 bg-emerald-950/40"
                  : "text-slate-400"
              }`}
            >
              {match.played ? match.score_b : "-"}
            </span>
          </div>
        </div>

        {match.played && userInMatch ? (
          <div className="pt-1 border-t border-lol-gold-500/20 text-right">
            <span className="text-[10px] text-lol-gold-300 font-medium hover:underline">
              Ver resumo da série &rarr;
            </span>
          </div>
        ) : (
          <div className="h-[15px]" />
        )}
      </div>
    );
  };

  return (
    <div className="space-y-8">
      {/* Banner de Campeão quando o torneio estiver finalizado */}
      {championTeam && (
        <div className="lol-frame bg-gradient-to-r from-lol-gold-700/60 via-lol-gold-600/40 to-lol-gold-700/60 border-2 border-lol-gold-400/80 rounded-2xl p-6 text-center shadow-[0_0_40px_rgba(200,170,110,0.3)] relative overflow-hidden">
          <div className="flex flex-col items-center justify-center space-y-2">
            <div className="w-16 h-16 rounded-full bg-lol-gold-400/20 border-2 border-lol-gold-300 flex items-center justify-center shadow-[0_0_20px_rgba(200,170,110,0.6)]">
              <svg
                className="w-8 h-8 text-lol-gold-200"
                viewBox="0 0 24 24"
                fill="currentColor"
              >
                <path d="M12 2l2.4 7.2h7.6l-6.1 4.5 2.3 7.3-6.2-4.6-6.2 4.6 2.3-7.3-6.1-4.5h7.6z" />
              </svg>
            </div>
            <span className="text-xs uppercase font-bold tracking-widest text-lol-gold-300">
              Campeão Mundial dos Campeões
            </span>
            <h2 className="font-cinzel text-3xl font-extrabold text-lol-gold-100 tracking-wider">
              {championTeam.name}
            </h2>
            {userFinalRank && (
              <span className="mt-1 px-3 py-1 rounded-full text-xs font-cinzel font-bold bg-lol-stone-950/80 border border-lol-gold-500/50 text-lol-gold-300">
                Sua Colocação Final: {userFinalRank}
              </span>
            )}
          </div>
        </div>
      )}

      {/* Árvore de Playoffs com Linhas de Conexão */}
      <div className="lol-frame bg-lol-stone-950/95 border border-lol-gold-500/40 rounded-2xl p-6 sm:p-8 shadow-2xl overflow-x-auto">
        <div className="min-w-[860px] flex items-stretch gap-2 sm:gap-4 relative">
          {/* Coluna 1: Quartas de Final (MD3) */}
          <div className="flex-1 flex flex-col">
            <div className="text-center pb-2 border-b border-lol-gold-500/30 mb-6">
              <h4 className="font-cinzel text-sm font-bold text-lol-gold-300">
                QUARTAS DE FINAL
              </h4>
              <span className="text-[11px] text-slate-400 uppercase tracking-wider">
                Melhor de 3 (MD3)
              </span>
            </div>

            <div className="h-[544px] flex flex-col justify-between">
              {/* Par 1: QF1 & QF2 (256px) */}
              <div className="h-[256px] flex flex-col justify-between">
                {renderSeriesCard(qfMatches[0], "QF1: 1ºA vs 4ºB")}
                {renderSeriesCard(qfMatches[1], "QF2: 2ºA vs 3ºB")}
              </div>

              {/* Par 2: QF3 & QF4 (256px) */}
              <div className="h-[256px] flex flex-col justify-between">
                {renderSeriesCard(qfMatches[2], "QF3: 1ºB vs 4ºA")}
                {renderSeriesCard(qfMatches[3], "QF4: 2ºB vs 3ºA")}
              </div>
            </div>
          </div>

          {/* Conectores QF -> SF */}
          <div className="w-8 sm:w-12 flex flex-col">
            <div
              className="text-center pb-2 border-b border-transparent mb-6 select-none opacity-0"
              aria-hidden="true"
            >
              <h4 className="font-cinzel text-sm font-bold">&nbsp;</h4>
              <span className="text-[11px] uppercase tracking-wider block">&nbsp;</span>
            </div>

            <div className="h-[544px] flex flex-col justify-between">
              {/* Fork 1: QF1/QF2 -> SF1 */}
              <div className="h-[256px] w-full">
                <svg
                  className="w-full h-full text-lol-gold-500/60 drop-shadow-[0_0_8px_rgba(200,170,110,0.3)]"
                  viewBox="0 0 40 256"
                  fill="none"
                  preserveAspectRatio="none"
                >
                  <path
                    d="M 0 58 H 20 V 198 H 0"
                    stroke="currentColor"
                    strokeWidth="2.5"
                  />
                  <path
                    d="M 20 128 H 40"
                    stroke="currentColor"
                    strokeWidth="2.5"
                  />
                  <circle cx="0" cy="58" r="3.5" fill="#c8aa6e" />
                  <circle cx="0" cy="198" r="3.5" fill="#c8aa6e" />
                  <circle cx="40" cy="128" r="3.5" fill="#c8aa6e" />
                </svg>
              </div>

              {/* Fork 2: QF3/QF4 -> SF2 */}
              <div className="h-[256px] w-full">
                <svg
                  className="w-full h-full text-lol-gold-500/60 drop-shadow-[0_0_8px_rgba(200,170,110,0.3)]"
                  viewBox="0 0 40 256"
                  fill="none"
                  preserveAspectRatio="none"
                >
                  <path
                    d="M 0 58 H 20 V 198 H 0"
                    stroke="currentColor"
                    strokeWidth="2.5"
                  />
                  <path
                    d="M 20 128 H 40"
                    stroke="currentColor"
                    strokeWidth="2.5"
                  />
                  <circle cx="0" cy="58" r="3.5" fill="#c8aa6e" />
                  <circle cx="0" cy="198" r="3.5" fill="#c8aa6e" />
                  <circle cx="40" cy="128" r="3.5" fill="#c8aa6e" />
                </svg>
              </div>
            </div>
          </div>

          {/* Coluna 2: Semifinais (MD3) */}
          <div className="flex-1 flex flex-col">
            <div className="text-center pb-2 border-b border-lol-gold-500/30 mb-6">
              <h4 className="font-cinzel text-sm font-bold text-lol-gold-300">
                SEMIFINAIS
              </h4>
              <span className="text-[11px] text-slate-400 uppercase tracking-wider">
                Melhor de 3 (MD3)
              </span>
            </div>

            <div className="h-[544px] flex flex-col justify-between">
              <div className="h-[256px] flex items-center">
                <div className="w-full">
                  {renderSeriesCard(sfMatches[0], "SF1: Venc. QF1 x Venc. QF2")}
                </div>
              </div>
              <div className="h-[256px] flex items-center">
                <div className="w-full">
                  {renderSeriesCard(sfMatches[1], "SF2: Venc. QF3 x Venc. QF4")}
                </div>
              </div>
            </div>
          </div>

          {/* Conectores SF -> Final */}
          <div className="w-8 sm:w-12 flex flex-col">
            <div
              className="text-center pb-2 border-b border-transparent mb-6 select-none opacity-0"
              aria-hidden="true"
            >
              <h4 className="font-cinzel text-sm font-bold">&nbsp;</h4>
              <span className="text-[11px] uppercase tracking-wider block">&nbsp;</span>
            </div>

            <div className="h-[544px] w-full">
              <svg
                className="w-full h-full text-lol-gold-400 drop-shadow-[0_0_12px_rgba(200,170,110,0.5)]"
                viewBox="0 0 40 544"
                fill="none"
                preserveAspectRatio="none"
              >
                <path
                  d="M 0 128 H 20 V 416 H 0"
                  stroke="currentColor"
                  strokeWidth="3"
                />
                <path
                  d="M 20 272 H 40"
                  stroke="currentColor"
                  strokeWidth="3"
                />
                <circle cx="0" cy="128" r="4" fill="#e4c885" />
                <circle cx="0" cy="416" r="4" fill="#e4c885" />
                <circle cx="40" cy="272" r="4.5" fill="#f0e6d2" />
              </svg>
            </div>
          </div>

          {/* Coluna 3: Grande Final (MD5) */}
          <div className="flex-1 flex flex-col">
            <div className="text-center pb-2 border-b border-lol-gold-500/30 mb-6">
              <h4 className="font-cinzel text-sm font-bold text-lol-gold-300">
                GRANDE FINAL
              </h4>
              <span className="text-[11px] text-slate-400 uppercase tracking-wider">
                Melhor de 5 (MD5)
              </span>
            </div>

            <div className="h-[544px] flex items-center">
              <div className="w-full">
                {renderSeriesCard(finalsMatches[0], "FINAL: Venc. SF1 x Venc. SF2")}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
