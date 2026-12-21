"use client";

import React, { useEffect, useState, useMemo } from "react";
import Link from "next/link";
import { api, ApiError } from "@/lib/api";
import {
  LeagueBracketResponse,
  LeagueStandingsResponse,
  Season,
  TeamSeason,
} from "@/lib/types";

export default function LeaguesPage() {
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [teamSeasons, setTeamSeasons] = useState<TeamSeason[]>([]);
  const [selectedSeasonId, setSelectedSeasonId] = useState<number | null>(null);
  const [standingsData, setStandingsData] =
    useState<LeagueStandingsResponse | null>(null);
  const [bracketData, setBracketData] = useState<LeagueBracketResponse | null>(
    null
  );
  const [loading, setLoading] = useState<boolean>(true);
  const [simulating, setSimulating] = useState<boolean>(false);
  const [notSimulated, setNotSimulated] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [adminToken, setAdminToken] = useState<string | null>(null);

  // Active view tab: "standings" | "bracket"
  const [activeTab, setActiveTab] = useState<"standings" | "bracket">(
    "standings"
  );

  // Map of team_season_id -> TeamSeason
  const teamMap = useMemo(() => {
    const map: Record<number, TeamSeason> = {};
    for (const ts of teamSeasons) {
      map[ts.id] = ts;
    }
    return map;
  }, [teamSeasons]);

  const getTeamName = (id: number) => {
    const ts = teamMap[id];
    return ts ? `${ts.team_name} (${ts.team_acronym})` : `Time #${id}`;
  };

  const getTeamAcronym = (id: number) => {
    const ts = teamMap[id];
    return ts ? ts.team_acronym : `#${id}`;
  };

  useEffect(() => setAdminToken(localStorage.getItem("ff15_admin_token")), []);

  // 1. Load seasons and team seasons on mount
  useEffect(() => {
    let isMounted = true;

    async function init() {
      try {
        setLoading(true);
        const [seasonsList, teamsList] = await Promise.all([
          api.listSeasons(),
          api.listTeamSeasons().catch(() => [] as TeamSeason[]),
        ]);

        if (!isMounted) return;

        setSeasons(seasonsList);
        setTeamSeasons(teamsList);

        if (seasonsList.length > 0) {
          setSelectedSeasonId(seasonsList[0].id);
        }
      } catch (err: unknown) {
        if (!isMounted) return;
        const msg =
          err instanceof Error ? err.message : "Erro ao carregar temporadas.";
        setError(msg);
      } finally {
        if (isMounted) setLoading(false);
      }
    }

    init();

    return () => {
      isMounted = false;
    };
  }, []);

  // 2. Fetch standings & bracket when selectedSeasonId changes
  useEffect(() => {
    if (!selectedSeasonId) return;

    let isMounted = true;

    async function loadSeasonData(seasonId: number) {
      try {
        setLoading(true);
        setError(null);
        setNotSimulated(false);

        const [standings, bracket] = await Promise.all([
          api.getLeagueStandings(seasonId),
          api.getLeagueBracket(seasonId),
        ]);

        if (!isMounted) return;
        setStandingsData(standings);
        setBracketData(bracket);
      } catch (err: unknown) {
        if (!isMounted) return;

        if (err instanceof ApiError && err.status === 404) {
          // Season not simulated yet
          setNotSimulated(true);
          setStandingsData(null);
          setBracketData(null);
        } else {
          const msg =
            err instanceof Error
              ? err.message
              : "Erro ao carregar dados da temporada.";
          setError(msg);
        }
      } finally {
        if (isMounted) setLoading(false);
      }
    }

    loadSeasonData(selectedSeasonId);

    return () => {
      isMounted = false;
    };
  }, [selectedSeasonId]);

  // 3. Handle Simulate League
  const handleSimulateLeague = async (token?: string | null) => {
    if (!selectedSeasonId) return;
    // Trocar a season no <select> enquanto a simulação está em voo não pode
    // deixar o resultado da season antiga sobrescrever a tela da nova.
    const requestedSeasonId = selectedSeasonId;

    try {
      setSimulating(true);
      setError(null);

      const result = await api.simulateLeague(requestedSeasonId, null, token);
      if (requestedSeasonId !== selectedSeasonId) return;

      // Populate standings and bracket from result
      setStandingsData({
        groups: result.groups,
        final_standings: result.final_standings,
      });
      setBracketData({
        ties: result.playoff,
        champion_team_season_id: result.champion_team_season_id,
      });
      setNotSimulated(false);
    } catch (err: unknown) {
      if (requestedSeasonId !== selectedSeasonId) return;
      const msg =
        err instanceof Error
          ? err.message
          : "Erro ao simular temporada completa.";
      setError(msg);
    } finally {
      if (requestedSeasonId === selectedSeasonId) setSimulating(false);
    }
  };

  const selectedSeason = seasons.find((s) => s.id === selectedSeasonId);

  return (
    <div className="container mx-auto max-w-6xl px-4 py-8 space-y-8">
      {/* Top Header & Season Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-800">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-100 flex items-center gap-3">
            <span className="p-2 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-600/10 border border-cyan-500/30 text-cyan-400">
              <svg
                className="w-6 h-6"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"
                />
              </svg>
            </span>
            Ligas & Classificação
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Acompanhe a tabela da fase de grupos, chaveamento de playoffs e a
            árvore de classificação completa da temporada.
          </p>
        </div>

        {/* Season dropdown selector */}
        <div className="flex items-center gap-3">
          <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider whitespace-nowrap">
            Temporada:
          </label>
          <select
            value={selectedSeasonId ?? ""}
            onChange={(e) => setSelectedSeasonId(Number(e.target.value))}
            disabled={simulating}
            className="bg-slate-900 border border-slate-700 text-slate-100 rounded-xl px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-400 font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {seasons.map((s) => (
              <option key={s.id} value={s.id}>
                {s.league} - {s.year} {s.split_name} ({s.region})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-sm flex items-center justify-between">
          <div className="flex items-center gap-3">
            <svg
              className="w-5 h-5 text-rose-400 flex-shrink-0"
              viewBox="0 0 20 20"
              fill="currentColor"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                clipRule="evenodd"
              />
            </svg>
            <span>{error}</span>
          </div>
          <button
            onClick={() => setError(null)}
            className="text-rose-400 hover:text-rose-200 text-xs underline font-medium"
          >
            Fechar
          </button>
        </div>
      )}

      {/* Main Content Area */}
      {loading ? (
        <div className="flex flex-col items-center justify-center p-20 space-y-4 bg-slate-900/40 border border-slate-800 rounded-2xl">
          <div className="w-10 h-10 border-4 border-cyan-500/30 border-t-cyan-400 rounded-full animate-spin" />
          <span className="text-sm font-mono text-slate-400">
            Carregando tabela e chaveamento da temporada...
          </span>
        </div>
      ) : notSimulated ? (
        /* Empty / Not Simulated CTA State */
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-8 sm:p-12 text-center space-y-6 max-w-2xl mx-auto shadow-2xl backdrop-blur-md">
          <div className="w-16 h-16 rounded-2xl bg-cyan-500/10 border border-cyan-500/30 mx-auto flex items-center justify-center text-cyan-400">
            <svg
              className="w-8 h-8"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
              />
            </svg>
          </div>

          <div className="space-y-2">
            <h2 className="text-2xl font-bold text-slate-100">
              Temporada Não Simulada
            </h2>
            <p className="text-sm text-slate-400 max-w-md mx-auto leading-relaxed">
              A temporada{" "}
              <strong className="text-slate-200">
                {selectedSeason
                  ? `${selectedSeason.league} ${selectedSeason.year} ${selectedSeason.split_name}`
                  : "selecionada"}
              </strong>{" "}
              ainda não possui partidas computadas. Você pode simular todos os
              jogos da fase de grupos e playoffs com um clique.
            </p>
          </div>

          <div className="pt-2">
            <button
              onClick={() => handleSimulateLeague()}
              disabled={simulating}
              className="px-8 py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-extrabold text-sm uppercase tracking-wider shadow-lg hover:shadow-cyan-500/25 transition-all flex items-center gap-2.5 mx-auto disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {simulating ? (
                <>
                  <div className="w-4 h-4 border-2 border-slate-950 border-t-transparent rounded-full animate-spin" />
                  <span>Simulando Temporada Completa...</span>
                </>
              ) : (
                <>
                  <svg
                    className="w-5 h-5"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
                    />
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                    />
                  </svg>
                  <span>Simular Temporada Completa</span>
                </>
              )}
            </button>
          </div>
        </div>
      ) : (
        /* Simulated Content: Tabs & Data Display */
        <div className="space-y-6">
          {/* Top Bar: Tabs Navigation + Force Resimulate Button */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <button
                onClick={() => setActiveTab("standings")}
                className={`px-5 py-2.5 rounded-xl text-sm font-bold transition-all flex items-center gap-2 ${
                  activeTab === "standings"
                    ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
                }`}
              >
                <svg
                  className="w-4 h-4"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M3 10h18M3 14h18m-9-4v8m-7 0h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
                  />
                </svg>
                Tabela de Classificação (Standings)
              </button>

              <button
                onClick={() => setActiveTab("bracket")}
                className={`px-5 py-2.5 rounded-xl text-sm font-bold transition-all flex items-center gap-2 ${
                  activeTab === "bracket"
                    ? "bg-amber-500/20 text-amber-300 border border-amber-500/40 shadow-sm"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
                }`}
              >
                <svg
                  className="w-4 h-4"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"
                  />
                </svg>
                Playoffs (Bracket)
              </button>
            </div>

            {/* Refazer apaga a liga que todos veem: só para admin */}
            {adminToken && (
              <button
                onClick={() => handleSimulateLeague(adminToken)}
                disabled={simulating}
                className="px-4 py-2 rounded-lg bg-slate-800/80 hover:bg-slate-800 border border-slate-700 text-xs font-semibold text-slate-300 hover:text-slate-100 transition-all flex items-center gap-2 self-end sm:self-center disabled:opacity-50"
                title="Recalcula toda a simulação da temporada gerando novos confrontos"
              >
                <svg
                  className={`w-3.5 h-3.5 text-slate-400 ${
                    simulating ? "animate-spin" : ""
                  }`}
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                  />
                </svg>
                <span>{simulating ? "Re-simulando..." : "Re-simular Temporada"}</span>
              </button>
            )}
          </div>

          {/* Standings Tab */}
          {activeTab === "standings" && standingsData && (
            <div className="space-y-8">
              {/* Groups Tables Grid */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {Object.entries(standingsData.groups).map(([groupKey, rows]) => (
                  <div
                    key={groupKey}
                    className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4"
                  >
                    <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                      <div className="flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full bg-cyan-400" />
                        <h2 className="text-lg font-bold text-slate-100">
                          Grupo {groupKey}
                        </h2>
                      </div>
                      <span className="text-xs font-mono text-slate-400">
                        Top 2 avançam para os Playoffs
                      </span>
                    </div>

                    <div className="overflow-x-auto">
                      <table className="w-full text-left border-collapse">
                        <thead>
                          <tr className="border-b border-slate-800 text-[11px] font-mono font-bold uppercase tracking-wider text-slate-400">
                            <th className="py-2.5 px-3">#</th>
                            <th className="py-2.5 px-3">Equipe</th>
                            <th className="py-2.5 px-2 text-center" title="Vitórias em séries">
                              V
                            </th>
                            <th className="py-2.5 px-2 text-center" title="Derrotas em séries">
                              D
                            </th>
                            <th className="py-2.5 px-2 text-center" title="Saldo de Games">
                              SG
                            </th>
                            <th className="py-2.5 px-2 text-center" title="Jogos Ganhos / Perdidos">
                              JG-JP
                            </th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/60 text-xs">
                          {rows.map((row) => {
                            const isPlayoffQualified = row.rank <= 2;
                            const diff = row.games_won - row.games_lost;

                            return (
                              <tr
                                key={row.team_season_id}
                                className={`hover:bg-slate-800/40 transition-colors ${
                                  isPlayoffQualified
                                    ? "bg-cyan-950/10"
                                    : ""
                                }`}
                              >
                                <td className="py-3 px-3 font-mono font-bold">
                                  <span
                                    className={`inline-flex items-center justify-center w-6 h-6 rounded-md text-xs ${
                                      isPlayoffQualified
                                        ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 font-bold"
                                        : "bg-slate-800 text-slate-400"
                                    }`}
                                  >
                                    {row.rank}
                                  </span>
                                </td>
                                <td className="py-3 px-3 font-semibold text-slate-200">
                                  <div className="flex items-center gap-2">
                                    <span className="font-mono text-cyan-400 text-xs font-bold">
                                      {getTeamAcronym(row.team_season_id)}
                                    </span>
                                    <span className="truncate max-w-[140px] sm:max-w-[180px]">
                                      {teamMap[row.team_season_id]?.team_name ||
                                        `Time #${row.team_season_id}`}
                                    </span>
                                  </div>
                                </td>
                                <td className="py-3 px-2 text-center font-mono font-bold text-emerald-400">
                                  {row.wins}
                                </td>
                                <td className="py-3 px-2 text-center font-mono text-rose-400">
                                  {row.losses}
                                </td>
                                <td className="py-3 px-2 text-center font-mono font-semibold text-slate-300">
                                  {diff > 0 ? `+${diff}` : diff}
                                </td>
                                <td className="py-3 px-2 text-center font-mono text-slate-400">
                                  {row.games_won}-{row.games_lost}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                ))}
              </div>

              {/* Final Standings (Classificação Geral) */}
              <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                    <svg
                      className="w-5 h-5 text-amber-400"
                      viewBox="0 0 20 20"
                      fill="currentColor"
                    >
                      <path d="M10 2a1 1 0 011 1v1.323l3.954 1.582 1.599-.8a1 1 0 01.894 1.79l-1.233.616 1.738 5.42a1 1 0 01-.285 1.05A3.989 3.989 0 0115 15a3.989 3.989 0 01-2.667-1.019 1 1 0 01-.285-1.05l1.715-5.349L11 6.477V16h2a1 1 0 110 2H7a1 1 0 110-2h2V6.477L6.237 7.582l1.715 5.349a1 1 0 01-.285 1.05A3.989 3.989 0 015 15a3.989 3.989 0 01-2.667-1.019 1 1 0 01-.285-1.05l1.738-5.42-1.233-.617a1 1 0 01.894-1.788l1.599.799L9 4.323V3a1 1 0 011-1z" />
                    </svg>
                    Classificação Geral Final
                  </h2>
                  <span className="text-xs font-mono text-slate-400">
                    Resultado dos Playoffs & Temporada Regular
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                  {standingsData.final_standings.map((fs) => {
                    const isChampion = fs.standing === 1;
                    const isRunnerUp = fs.standing === 2;
                    const isTop4 = fs.standing <= 4;

                    return (
                      <div
                        key={fs.team_season_id}
                        className={`p-3.5 rounded-xl border flex items-center gap-3 transition-all ${
                          isChampion
                            ? "bg-amber-950/30 border-amber-500/40 shadow-sm"
                            : isRunnerUp
                            ? "bg-slate-800/50 border-slate-600/50"
                            : isTop4
                            ? "bg-slate-900/50 border-slate-700/50"
                            : "bg-slate-950/40 border-slate-800/80"
                        }`}
                      >
                        <div
                          className={`w-9 h-9 rounded-lg flex items-center justify-center font-mono font-black text-sm flex-shrink-0 ${
                            isChampion
                              ? "bg-amber-500 text-slate-950 shadow-md shadow-amber-500/20"
                              : isRunnerUp
                              ? "bg-slate-300 text-slate-950"
                              : isTop4
                              ? "bg-amber-950 text-amber-400 border border-amber-600/40"
                              : "bg-slate-800 text-slate-400"
                          }`}
                        >
                          {fs.standing}º
                        </div>
                        <div className="overflow-hidden">
                          <span className="font-bold text-sm text-slate-200 block truncate">
                            {teamMap[fs.team_season_id]?.team_name ||
                              `Time #${fs.team_season_id}`}
                          </span>
                          <span className="text-xs font-mono text-slate-400">
                            {isChampion
                              ? "Campeão 🏆"
                              : isRunnerUp
                              ? "Vice-Campeão 🥈"
                              : isTop4
                              ? "Semifinalista 🥉"
                              : "Fase de Grupos"}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {/* Bracket Tab */}
          {activeTab === "bracket" && bracketData && (
            <div className="space-y-8">
              {/* Champion Crown Banner */}
              {bracketData.champion_team_season_id && (
                <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-amber-950/50 via-slate-900 to-amber-950/50 border border-amber-500/40 p-6 text-center shadow-xl">
                  <div className="flex flex-col items-center justify-center space-y-2">
                    <div className="w-12 h-12 rounded-full bg-amber-500/20 border border-amber-400 flex items-center justify-center text-amber-400 shadow-[0_0_20px_rgba(245,158,11,0.3)]">
                      <svg
                        className="w-7 h-7"
                        viewBox="0 0 24 24"
                        fill="currentColor"
                      >
                        <path d="M5 16L3 5l5.5 5L12 4l3.5 6L21 5l-2 11H5zm14 3c0 .6-.4 1-1 1H6c-.6 0-1-.4-1-1v-1h14v1z" />
                      </svg>
                    </div>
                    <span className="text-xs font-mono font-bold uppercase tracking-widest text-amber-400">
                      Grande Campeão dos Playoffs
                    </span>
                    <h2 className="text-2xl sm:text-3xl font-black bg-gradient-to-r from-amber-200 via-amber-400 to-amber-100 bg-clip-text text-transparent">
                      {getTeamName(bracketData.champion_team_season_id)}
                    </h2>
                  </div>
                </div>
              )}

              {/* Visual Bracket Grid */}
              <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 sm:p-8 shadow-xl space-y-6">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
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
                        d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                      />
                    </svg>
                    Árvore de Playoffs Eliminatória
                  </h3>
                  <span className="text-xs font-mono text-slate-400">
                    Séries eliminatórias em formato Melhor de 3/5
                  </span>
                </div>

                {/* Bracket Columns: Round 1 (QF) -> Round 2 (SF) -> Round 3 (F) */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 relative">
                  {/* Round 1: Quarterfinals */}
                  <div className="space-y-4">
                    <div className="bg-slate-950/60 p-2.5 rounded-xl border border-slate-800 text-center font-mono font-bold text-xs uppercase tracking-wider text-cyan-400">
                      Quartas de Final (QF)
                    </div>
                    <div className="space-y-4">
                      {bracketData.ties
                        .filter((t) => t.round === 1)
                        .map((tie) => (
                          <BracketTieCard
                            key={tie.slot}
                            tie={tie}
                            getTeamName={getTeamName}
                            getTeamAcronym={getTeamAcronym}
                          />
                        ))}
                    </div>
                  </div>

                  {/* Round 2: Semifinals */}
                  <div className="space-y-4">
                    <div className="bg-slate-950/60 p-2.5 rounded-xl border border-slate-800 text-center font-mono font-bold text-xs uppercase tracking-wider text-amber-400">
                      Semifinais (SF)
                    </div>
                    <div className="space-y-4">
                      {bracketData.ties
                        .filter((t) => t.round === 2)
                        .map((tie) => (
                          <BracketTieCard
                            key={tie.slot}
                            tie={tie}
                            getTeamName={getTeamName}
                            getTeamAcronym={getTeamAcronym}
                          />
                        ))}
                    </div>
                  </div>

                  {/* Round 3: Finals */}
                  <div className="space-y-4">
                    <div className="bg-slate-950/60 p-2.5 rounded-xl border border-amber-500/30 text-center font-mono font-bold text-xs uppercase tracking-wider text-amber-300 bg-amber-950/30">
                      Grande Final (F) 👑
                    </div>
                    <div className="space-y-4">
                      {bracketData.ties
                        .filter((t) => t.round === 3)
                        .map((tie) => (
                          <BracketTieCard
                            key={tie.slot}
                            tie={tie}
                            getTeamName={getTeamName}
                            getTeamAcronym={getTeamAcronym}
                            isFinal
                          />
                        ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

interface BracketTieCardProps {
  tie: {
    slot: string;
    round: number;
    team_a_id: number;
    team_b_id: number;
    winner_id: number;
    match_id?: number | null;
    games_a?: number | null;
    games_b?: number | null;
  };
  getTeamName: (id: number) => string;
  getTeamAcronym: (id: number) => string;
  isFinal?: boolean;
}

function BracketTieCard({
  tie,
  getTeamName,
  getTeamAcronym,
  isFinal,
}: BracketTieCardProps) {
  const winnerIsA = tie.winner_id === tie.team_a_id;
  const winnerIsB = tie.winner_id === tie.team_b_id;

  return (
    <div
      className={`rounded-xl border p-4 space-y-3 transition-all ${
        isFinal
          ? "bg-slate-950/80 border-amber-500/40 shadow-lg shadow-amber-500/5"
          : "bg-slate-950/60 border-slate-800 hover:border-slate-700"
      }`}
    >
      {/* Slot header */}
      <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 border-b border-slate-800/80 pb-2">
        <span className="font-bold text-slate-300">{tie.slot}</span>
        {tie.match_id && (
          <Link
            href={`/simulation?teamA=${tie.team_a_id}&teamB=${tie.team_b_id}`}
            className="text-cyan-400 hover:text-cyan-300 underline text-[10px]"
            title="Simular confronto direto entre estas equipes"
          >
            Simular Novamente
          </Link>
        )}
      </div>

      {/* Team A row */}
      <div
        className={`flex items-center justify-between p-2 rounded-lg border ${
          winnerIsA
            ? "bg-amber-950/30 border-amber-500/40 text-amber-200 font-bold"
            : "bg-slate-900/30 border-slate-800 text-slate-400"
        }`}
      >
        <div className="flex items-center gap-2 truncate pr-2">
          {winnerIsA && (
            <svg
              className="w-3.5 h-3.5 text-amber-400 flex-shrink-0"
              viewBox="0 0 20 20"
              fill="currentColor"
            >
              <path
                fillRule="evenodd"
                d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                clipRule="evenodd"
              />
            </svg>
          )}
          <span className="font-mono text-xs text-slate-300">
            {getTeamAcronym(tie.team_a_id)}
          </span>
          <span className="text-xs truncate">{getTeamName(tie.team_a_id)}</span>
        </div>
        <span className="font-mono text-sm font-black pl-1">
          {tie.games_a !== null && tie.games_a !== undefined ? tie.games_a : "-"}
        </span>
      </div>

      {/* Team B row */}
      <div
        className={`flex items-center justify-between p-2 rounded-lg border ${
          winnerIsB
            ? "bg-amber-950/30 border-amber-500/40 text-amber-200 font-bold"
            : "bg-slate-900/30 border-slate-800 text-slate-400"
        }`}
      >
        <div className="flex items-center gap-2 truncate pr-2">
          {winnerIsB && (
            <svg
              className="w-3.5 h-3.5 text-amber-400 flex-shrink-0"
              viewBox="0 0 20 20"
              fill="currentColor"
            >
              <path
                fillRule="evenodd"
                d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                clipRule="evenodd"
              />
            </svg>
          )}
          <span className="font-mono text-xs text-slate-300">
            {getTeamAcronym(tie.team_b_id)}
          </span>
          <span className="text-xs truncate">{getTeamName(tie.team_b_id)}</span>
        </div>
        <span className="font-mono text-sm font-black pl-1">
          {tie.games_b !== null && tie.games_b !== undefined ? tie.games_b : "-"}
        </span>
      </div>
    </div>
  );
}
