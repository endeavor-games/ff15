"use client";

import React, { useEffect, useState } from "react";
import { GroupStandingRow, Tournament, TournamentMatch } from "@/lib/types";
import { getRankedTier } from "@/lib/tiers";

export interface GroupStageViewProps {
  tournament: Tournament;
  onMatchClick?: (match: TournamentMatch) => void;
}

export function GroupStageView({
  tournament,
  onMatchClick,
}: GroupStageViewProps) {
  const currentRound = tournament.state_data.current_round || 1;
  const [selectedRound, setSelectedRound] = useState<number>(
    Math.min(currentRound, 3)
  );

  // useState só roda o inicializador na 1ª renderização — sem isso, simular
  // uma rodada avança tournament.state_data.current_round mas a aba
  // selecionada ficava presa na rodada anterior até o clique manual.
  useEffect(() => {
    setSelectedRound(Math.min(currentRound, 3));
  }, [currentRound]);

  const standingsA: GroupStandingRow[] =
    tournament.state_data.standings["A"] || [];
  const standingsB: GroupStandingRow[] =
    tournament.state_data.standings["B"] || [];

  const roundMatches = (tournament.state_data.matches || []).filter(
    (m) => m.phase === "GROUPS" && m.round_num === selectedRound
  );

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

  return (
    <div className="space-y-8">
      {/* Grupos A e B lado a lado */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Grupo A */}
        <div className="lol-frame bg-lol-stone-900/90 border border-lol-gold-500/40 rounded-2xl p-5 shadow-lg relative overflow-hidden">
          <div className="flex items-center justify-between pb-3 border-b border-lol-gold-500/20 mb-4">
            <div className="flex items-center gap-2.5">
              <span className="w-2.5 h-2.5 rounded-full bg-lol-gold-400 shadow-[0_0_8px_rgba(200,155,60,0.8)]" />
              <h3 className="font-cinzel text-lg font-bold text-lol-gold-300 tracking-wider">
                GRUPO A
              </h3>
            </div>
            <span className="text-xs uppercase font-medium tracking-widest text-slate-400">
              Mundial dos Campeões
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-xs uppercase text-slate-400 border-b border-lol-stone-700/60 pb-2">
                  <th className="py-2 px-2.5 w-10 text-center">#</th>
                  <th className="py-2 px-3">Equipe</th>
                  <th className="py-2 px-3 text-center w-12">V</th>
                  <th className="py-2 px-3 text-center w-12">D</th>
                  <th className="py-2 px-3 text-center w-14">SG</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-lol-stone-800/40">
                {standingsA.map((row) => {
                  const team = teamsById[row.team_id];
                  const tier = typeof team?.overall === "number" ? getRankedTier(team.overall) : null;

                  return (
                    <tr
                      key={row.team_id}
                      className={`transition-colors ${
                        row.is_user
                          ? "bg-lol-gold-500/15 border-l-4 border-lol-gold-400 font-semibold text-lol-gold-100 shadow-[inset_0_0_15px_rgba(200,170,110,0.15)]"
                          : "text-slate-300 hover:bg-lol-stone-800/40"
                      }`}
                    >
                      <td className="py-3 px-2.5 text-center font-cinzel font-bold">
                        <span
                          className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-xs ${
                            row.rank === 1
                              ? "bg-lol-gold-500/30 text-lol-gold-300 border border-lol-gold-400/50"
                              : row.rank === 2
                              ? "bg-slate-700/40 text-slate-200"
                              : "text-slate-400"
                          }`}
                        >
                          {row.rank}
                        </span>
                      </td>
                      <td className="py-3 px-3">
                        <div className="flex items-center gap-2">
                          <span className="truncate">{row.team_name}</span>
                          {team?.overall !== undefined && (
                            <span
                              title={tier ? `Elo: ${tier.label}` : undefined}
                              className={`text-[10px] px-1.5 py-0.5 rounded font-mono font-bold border ${
                                tier ? tier.badgeBorder : "border-lol-gold-500/30"
                              } ${
                                tier ? tier.badgeBg : "bg-lol-stone-900/80"
                              } ${
                                tier ? tier.badgeText : "text-lol-gold-300"
                              }`}
                            >
                              OVR {Math.round(team.overall)}
                            </span>
                          )}
                          {row.is_user && (
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-extrabold uppercase bg-lol-gold-400 text-lol-stone-950 shadow-[0_0_8px_rgba(200,170,110,0.6)]">
                              VOCÊ
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-3 text-center font-bold text-emerald-400">
                        {row.wins}
                      </td>
                      <td className="py-3 px-3 text-center text-rose-400">
                        {row.losses}
                      </td>
                      <td className="py-3 px-3 text-center text-slate-300">
                        {row.game_diff > 0 ? `+${row.game_diff}` : row.game_diff}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Grupo B */}
        <div className="lol-frame bg-lol-stone-900/90 border border-lol-gold-500/40 rounded-2xl p-5 shadow-lg relative overflow-hidden">
          <div className="flex items-center justify-between pb-3 border-b border-lol-gold-500/20 mb-4">
            <div className="flex items-center gap-2.5">
              <span className="w-2.5 h-2.5 rounded-full bg-lol-cyan-400 shadow-[0_0_8px_rgba(10,200,185,0.8)]" />
              <h3 className="font-cinzel text-lg font-bold text-lol-cyan-300 tracking-wider">
                GRUPO B
              </h3>
            </div>
            <span className="text-xs uppercase font-medium tracking-widest text-slate-400">
              Mundial dos Campeões
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-xs uppercase text-slate-400 border-b border-lol-stone-700/60 pb-2">
                  <th className="py-2 px-2.5 w-10 text-center">#</th>
                  <th className="py-2 px-3">Equipe</th>
                  <th className="py-2 px-3 text-center w-12">V</th>
                  <th className="py-2 px-3 text-center w-12">D</th>
                  <th className="py-2 px-3 text-center w-14">SG</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-lol-stone-800/40">
                {standingsB.map((row) => {
                  const team = teamsById[row.team_id];
                  const tier = typeof team?.overall === "number" ? getRankedTier(team.overall) : null;

                  return (
                    <tr
                      key={row.team_id}
                      className={`transition-colors ${
                        row.is_user
                          ? "bg-lol-gold-500/15 border-l-4 border-lol-gold-400 font-semibold text-lol-gold-100 shadow-[inset_0_0_15px_rgba(200,170,110,0.15)]"
                          : "text-slate-300 hover:bg-lol-stone-800/40"
                      }`}
                    >
                      <td className="py-3 px-2.5 text-center font-cinzel font-bold">
                        <span
                          className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-xs ${
                            row.rank === 1
                              ? "bg-lol-cyan-500/30 text-lol-cyan-200 border border-lol-cyan-400/50"
                              : row.rank === 2
                              ? "bg-slate-700/40 text-slate-200"
                              : "text-slate-400"
                          }`}
                        >
                          {row.rank}
                        </span>
                      </td>
                      <td className="py-3 px-3">
                        <div className="flex items-center gap-2">
                          <span className="truncate">{row.team_name}</span>
                          {team?.overall !== undefined && (
                            <span
                              title={tier ? `Elo: ${tier.label}` : undefined}
                              className={`text-[10px] px-1.5 py-0.5 rounded font-mono font-bold border ${
                                tier ? tier.badgeBorder : "border-lol-gold-500/30"
                              } ${
                                tier ? tier.badgeBg : "bg-lol-stone-900/80"
                              } ${
                                tier ? tier.badgeText : "text-lol-gold-300"
                              }`}
                            >
                              OVR {Math.round(team.overall)}
                            </span>
                          )}
                          {row.is_user && (
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-extrabold uppercase bg-lol-gold-400 text-lol-stone-950 shadow-[0_0_8px_rgba(200,170,110,0.6)]">
                              VOCÊ
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-3 text-center font-bold text-emerald-400">
                        {row.wins}
                      </td>
                      <td className="py-3 px-3 text-center text-rose-400">
                        {row.losses}
                      </td>
                      <td className="py-3 px-3 text-center text-slate-300">
                        {row.game_diff > 0 ? `+${row.game_diff}` : row.game_diff}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Confrontos por Rodada */}
      <div className="lol-frame bg-lol-stone-900/90 border border-lol-gold-500/40 rounded-2xl p-6 shadow-xl space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-lol-gold-500/20">
          <div>
            <h3 className="font-cinzel text-lg font-bold text-lol-gold-300">
              Confrontos da Fase de Grupos
            </h3>
            <p className="text-xs text-slate-400">
              Partidas MD1 em turno único dentro de cada grupo
            </p>
          </div>

          {/* Seletor de Rodadas (1, 2, 3) */}
          <div className="flex items-center gap-2 bg-lol-stone-950/80 p-1.5 rounded-xl border border-lol-gold-500/30">
            {[1, 2, 3].map((round) => (
              <button
                key={round}
                type="button"
                onClick={() => setSelectedRound(round)}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-cinzel font-bold transition-all ${
                  selectedRound === round
                    ? "bg-lol-gold-400 text-lol-stone-950 shadow-[0_0_12px_rgba(200,170,110,0.5)] scale-105"
                    : "text-slate-400 hover:text-slate-200 hover:bg-lol-stone-800/60"
                }`}
              >
                Rodada {round}
              </button>
            ))}
          </div>
        </div>

        {/* Lista de Partidas da Rodada Selecionada */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {roundMatches.map((match) => {
            const teamA = teamsById[match.team_a_id] || {
              name: `Team ${match.team_a_id}`,
              is_user: false,
            };
            const teamB = teamsById[match.team_b_id] || {
              name: `Team ${match.team_b_id}`,
              is_user: false,
            };
            const tierA = typeof teamA?.overall === "number" ? getRankedTier(teamA.overall) : null;
            const tierB = typeof teamB?.overall === "number" ? getRankedTier(teamB.overall) : null;
            const userInMatch = teamA.is_user || teamB.is_user;

            return (
              <div
                key={match.id}
                onClick={() => match.played && onMatchClick?.(match)}
                className={`rounded-xl p-4 border transition-all ${
                  userInMatch
                    ? "bg-lol-gold-500/10 border-lol-gold-400/60 shadow-[0_0_15px_rgba(200,170,110,0.2)]"
                    : "bg-lol-stone-800/40 border-lol-stone-700/60 hover:border-lol-gold-500/30"
                } ${
                  match.played
                    ? "cursor-pointer hover:scale-[1.01]"
                    : "opacity-80"
                }`}
              >
                <div className="flex items-center justify-between text-xs text-slate-400 mb-3 pb-2 border-b border-lol-stone-700/40">
                  <span className="font-semibold text-lol-gold-400/90">
                    Grupo {match.group_name} • MD1
                  </span>
                  {match.played ? (
                    <span className="text-emerald-400 flex items-center gap-1 font-medium">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      Encerrada
                    </span>
                  ) : (
                    <span className="text-slate-400">Pendente</span>
                  )}
                </div>

                <div className="space-y-2.5">
                  {/* Time A */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span
                        className={`font-semibold ${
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
                      )}
                      {teamA.is_user && (
                        <span className="px-1 py-0.2 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950">
                          VOCÊ
                        </span>
                      )}
                    </div>
                    {match.played && (
                      <span
                        className={`font-cinzel text-base font-bold ${
                          match.winner_id === match.team_a_id
                            ? "text-emerald-400"
                            : "text-slate-500"
                        }`}
                      >
                        {match.score_a}
                      </span>
                    )}
                  </div>

                  {/* Time B */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span
                        className={`font-semibold ${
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
                      )}
                      {teamB.is_user && (
                        <span className="px-1 py-0.2 rounded text-[9px] font-extrabold bg-lol-gold-400 text-lol-stone-950">
                          VOCÊ
                        </span>
                      )}
                    </div>
                    {match.played && (
                      <span
                        className={`font-cinzel text-base font-bold ${
                          match.winner_id === match.team_b_id
                            ? "text-emerald-400"
                            : "text-slate-500"
                        }`}
                      >
                        {match.score_b}
                      </span>
                    )}
                  </div>
                </div>

                {match.played && userInMatch && (
                  <div className="mt-3 pt-2 border-t border-lol-gold-500/20 flex justify-end">
                    <span className="text-[11px] text-lol-gold-300 font-medium hover:underline">
                      Ver narrativa da partida &rarr;
                    </span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
