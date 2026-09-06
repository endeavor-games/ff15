"use client";

import React, { useEffect, useState, useCallback } from "react";
import { api, ApiError } from "@/lib/api";
import { Run, RunSummary, Role, Tournament, RunDifficulty } from "@/lib/types";
import { RiftBoard } from "@/components/manager/RiftBoard";
import { DraftHand } from "@/components/manager/DraftHand";
import { RosterLockedView } from "@/components/manager/RosterLockedView";
import { TournamentDashboard } from "@/components/manager/tournament/TournamentDashboard";

export default function ManagerPage() {
  const [run, setRun] = useState<Run | null>(null);
  const [tournament, setTournament] = useState<Tournament | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [actionLoading, setActionLoading] = useState<boolean>(false);
  const [startingTournament, setStartingTournament] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [highlightRole, setHighlightRole] = useState<Role | null>(null);
  const [recentRuns, setRecentRuns] = useState<RunSummary[]>([]);
  const [selectedDifficulty, setSelectedDifficulty] = useState<RunDifficulty>("normal");

  // Load runs on mount
  const loadInitialState = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const runsList = await api.listRuns();
      setRecentRuns(runsList);

      // Check if there is an active DRAFTING or TOURNAMENT run
      const activeRun = runsList.find(
        (r) =>
          r.status === "DRAFTING" ||
          r.status === "TOURNAMENT_GROUPS" ||
          r.status === "TOURNAMENT_PLAYOFFS"
      );
      if (activeRun) {
        const fullRun = await api.getRun(activeRun.id);
        setRun(fullRun);
        if (
          fullRun.status === "TOURNAMENT_GROUPS" ||
          fullRun.status === "TOURNAMENT_PLAYOFFS" ||
          fullRun.status === "COMPLETED"
        ) {
          try {
            const t = await api.getTournament(fullRun.id);
            setTournament(t);
          } catch {
            setTournament(null);
          }
        } else {
          setTournament(null);
        }
      } else {
        setRun(null);
        setTournament(null);
      }
    } catch (err: unknown) {
      const message =
        err instanceof ApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "Erro ao conectar com o servidor.";
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadInitialState();
  }, [loadInitialState]);

  // Refresh recent runs list in background
  const refreshRunsList = async () => {
    try {
      const list = await api.listRuns();
      setRecentRuns(list);
    } catch {
      // Background refresh silent fail
    }
  };

  // Start new run with selected difficulty and 100% randomness
  const handleStartRun = async () => {
    setActionLoading(true);
    setError(null);
    try {
      const newRun = await api.startRun({ difficulty: selectedDifficulty });
      setRun(newRun);
      setTournament(null);
      refreshRunsList();
    } catch (err: unknown) {
      const message =
        err instanceof ApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "Falha ao iniciar novo draft.";
      setError(message);
    } finally {
      setActionLoading(false);
    }
  };

  // Pick card
  const handlePickCard = async (playerSeasonId: number) => {
    if (!run) return;
    setActionLoading(true);
    setError(null);
    try {
      const updatedRun = await api.pickCard(run.id, playerSeasonId);
      setRun(updatedRun);
      if (updatedRun.status === "ROSTER_LOCKED") {
        refreshRunsList();
      }
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 404) {
        setError(
          "Esta sessão de draft não foi encontrada no servidor (o banco de dados foi atualizado). Inicie um novo draft abaixo."
        );
        setRun(null);
        refreshRunsList();
        return;
      }
      const message =
        err instanceof ApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "Não foi possível selecionar esta carta.";
      setError(message);
    } finally {
      setActionLoading(false);
      setHighlightRole(null);
    }
  };

  // Global reroll
  const handleReroll = async () => {
    if (!run || run.rerolls_remaining <= 0) return;
    setActionLoading(true);
    setError(null);
    try {
      const updatedRun = await api.rerollHand(run.id);
      setRun(updatedRun);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 404) {
        setError(
          "Esta sessão de draft não foi encontrada no servidor (o banco de dados foi atualizado). Inicie um novo draft abaixo."
        );
        setRun(null);
        refreshRunsList();
        return;
      }
      const message =
        err instanceof ApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "Não foi possível re-rolar a mão.";
      setError(message);
    } finally {
      setActionLoading(false);
    }
  };

  // Load a historical run
  const handleLoadRun = async (runId: number) => {
    setActionLoading(true);
    setError(null);
    try {
      const fullRun = await api.getRun(runId);
      setRun(fullRun);
      if (
        fullRun.status === "TOURNAMENT_GROUPS" ||
        fullRun.status === "TOURNAMENT_PLAYOFFS" ||
        fullRun.status === "COMPLETED"
      ) {
        try {
          const t = await api.getTournament(fullRun.id);
          setTournament(t);
        } catch {
          setTournament(null);
        }
      } else {
        setTournament(null);
      }
    } catch (err: unknown) {
      const message =
        err instanceof ApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "Erro ao carregar draft.";
      setError(message);
    } finally {
      setActionLoading(false);
    }
  };

  // Start tournament for locked roster
  const handleStartTournament = async () => {
    if (!run) return;
    setStartingTournament(true);
    setError(null);
    try {
      const t = await api.startTournament(run.id);
      setTournament(t);
      const updatedRun = await api.getRun(run.id);
      setRun(updatedRun);
      refreshRunsList();
    } catch (err: unknown) {
      const message =
        err instanceof ApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "Erro ao iniciar o Mundial dos Campeões.";
      setError(message);
    } finally {
      setStartingTournament(false);
    }
  };

  // Format date
  const formatDate = (isoString: string) => {
    try {
      const d = new Date(isoString);
      return new Intl.DateTimeFormat("pt-BR", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      }).format(d);
    } catch {
      return isoString;
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-12 text-center">
        <div className="relative w-16 h-16 mb-4 flex items-center justify-center">
          <div className="absolute inset-0 rounded-full border-2 border-dashed border-lol-gold-400 animate-spin" />
          <svg
            className="w-8 h-8 text-lol-gold-300"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <polygon points="12 2 2 8.5 4 15.5 12 22 20 15.5 22 8.5 12 2" />
          </svg>
        </div>
        <p className="font-cinzel text-lg font-bold text-lol-gold-100 tracking-wider">
          Carregando Modo Manager...
        </p>
        <p className="text-xs font-cinzel text-lol-gold-300/70 mt-1 tracking-widest uppercase">
          Consultando Arquivos de Runeterra
        </p>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      {/* Error notification banner */}
      {error && (
        <div
          role="alert"
          className="flex items-center justify-between p-4 rounded-xl bg-lol-red-900/80 border border-lol-red-400/60 text-lol-red-300 shadow-xl animate-in fade-in duration-200 font-cinzel"
        >
          <div className="flex items-center space-x-3">
            <svg
              className="w-5 h-5 text-lol-red-400 flex-shrink-0"
              viewBox="0 0 20 20"
              fill="currentColor"
            >
              <path
                fillRule="evenodd"
                d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
                clipRule="evenodd"
              />
            </svg>
            <span className="text-sm font-medium">{error}</span>
          </div>
          <button
            type="button"
            onClick={() => setError(null)}
            className="p-1 rounded-md text-lol-red-300 hover:text-white hover:bg-lol-red-900/60 transition-colors"
            aria-label="Dispensar aviso de erro"
          >
            <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
              <path
                fillRule="evenodd"
                d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        </div>
      )}

      {/* VIEW 1: DRAFT LOBBY (No active run) */}
      {!run && (
        <div className="space-y-8">
          {/* Hero Banner for Manager Lobby */}
          <div className="relative overflow-hidden rounded-3xl lol-frame border-2 border-lol-gold-500/80 p-8 sm:p-12 shadow-[0_0_50px_rgba(0,0,0,0.9)] text-center">
            {/* Background Backdrop Runeterra */}
            <div className="absolute inset-0 bg-[url('/img/runeterra-landscape.jpg')] bg-cover bg-center opacity-25 pointer-events-none" />
            <div className="absolute inset-0 bg-gradient-to-b from-lol-stone-950/80 via-lol-stone-950/90 to-lol-stone-950 pointer-events-none" />

            {/* Antique Filigree Corners */}
            <div className="lol-corner-tl" />
            <div className="lol-corner-tr" />
            <div className="lol-corner-bl" />
            <div className="lol-corner-br" />

            {/* Inner frame contour */}
            <div className="absolute inset-2 rounded-2xl border border-lol-gold-500/20 pointer-events-none" />

            <div className="relative z-10 max-w-3xl mx-auto space-y-5">
              <div className="inline-flex items-center space-x-2 px-4 py-1.5 rounded-full text-xs font-cinzel font-bold uppercase tracking-widest bg-lol-gold-500/20 text-lol-gold-200 border border-lol-gold-400/50 shadow-[0_0_12px_rgba(200,170,110,0.3)]">
                <span className="w-2 h-2 rounded-full bg-lol-gold-300 animate-pulse" />
                <span>Modo Manager • Temporada Competitiva</span>
              </div>

              <h1 className="text-3xl sm:text-5xl lg:text-6xl font-cinzel font-black tracking-widest text-lol-gold drop-shadow-[0_4px_10px_rgba(0,0,0,0.9)] leading-tight uppercase">
                Monte seu Quinteto no Summoner&apos;s Rift
              </h1>

              <p className="text-sm sm:text-base font-cinzel text-lol-gold-200/80 max-w-2xl mx-auto leading-relaxed tracking-wide">
                Contrate 5 pro-players de elite (LCK, LPL, LEC, LCS e CBLOL) em um draft estratégico por rodadas.
                Gerencie re-rolls, alinhe químicas de equipe e forje uma escalação lendária.
              </p>

              {/* Seletor de Dificuldade */}
              <div className="pt-2 max-w-md mx-auto">
                <div className="text-[11px] font-cinzel font-bold uppercase tracking-widest text-lol-gold-300/90 mb-2.5">
                  Dificuldade do Draft & Torneio
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-left">
                  {/* Normal */}
                  <button
                    type="button"
                    onClick={() => setSelectedDifficulty("normal")}
                    className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                      selectedDifficulty === "normal"
                        ? "bg-lol-gold-500/20 border-lol-gold-400 shadow-[0_0_15px_rgba(200,170,110,0.3)] ring-1 ring-lol-gold-400"
                        : "bg-lol-stone-900/80 border-lol-stone-700/60 hover:border-lol-gold-500/40 opacity-75 hover:opacity-100"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-cinzel font-bold text-xs text-lol-gold-100 uppercase">
                        Normal
                      </span>
                      {selectedDifficulty === "normal" && (
                        <span className="w-2 h-2 rounded-full bg-lol-gold-400" />
                      )}
                    </div>
                    <p className="text-[11px] text-slate-300 leading-snug">
                      Draft aberto com OVR visível e raridade padrão.
                    </p>
                  </button>

                  {/* Desafiante */}
                  <button
                    type="button"
                    onClick={() => setSelectedDifficulty("challenger")}
                    className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                      selectedDifficulty === "challenger"
                        ? "bg-cyan-950/40 border-cyan-400 shadow-[0_0_20px_rgba(0,240,255,0.3)] ring-1 ring-cyan-400"
                        : "bg-lol-stone-900/80 border-lol-stone-700/60 hover:border-cyan-500/40 opacity-75 hover:opacity-100"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <div className="flex items-center gap-1.5">
                        <span className="font-cinzel font-bold text-xs text-cyan-200 uppercase">
                          Desafiante
                        </span>
                        <span className="px-1 py-0.2 rounded text-[8px] font-black bg-cyan-500/20 text-cyan-300 border border-cyan-400/40 uppercase tracking-wider">
                          Hardcore
                        </span>
                      </div>
                      {selectedDifficulty === "challenger" && (
                        <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
                      )}
                    </div>
                    <p className="text-[11px] text-slate-300 leading-snug">
                      Draft às Cegas! OVR oculto até travar elenco.
                    </p>
                  </button>
                </div>
              </div>

              {/* Start Run Button */}
              <div className="pt-4 flex flex-col items-center justify-center max-w-md mx-auto">
                <button
                  type="button"
                  disabled={actionLoading}
                  onClick={() => handleStartRun()}
                  className="w-full sm:w-auto px-10 py-3.5 rounded-xl font-cinzel text-base tracking-widest uppercase lol-btn-gold active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-3 cursor-pointer shadow-[0_0_30px_rgba(200,170,110,0.6)]"
                >
                  {actionLoading ? (
                    <span className="flex items-center gap-2">
                      <svg
                        className="animate-spin h-5 w-5 text-lol-stone-950"
                        viewBox="0 0 24 24"
                        fill="none"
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
                      <span>Iniciando Draft...</span>
                    </span>
                  ) : (
                    <>
                      <span>
                        Iniciar Draft {selectedDifficulty === "challenger" ? "Desafiante" : "Normal"}
                      </span>
                      <svg
                        className="w-5 h-5 text-lol-stone-950"
                        viewBox="0 0 20 20"
                        fill="currentColor"
                      >
                        <path
                          fillRule="evenodd"
                          d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z"
                          clipRule="evenodd"
                        />
                      </svg>
                    </>
                  )}
                </button>
                <span className="text-[11px] font-cinzel text-lol-gold-300/60 mt-2 tracking-wider">
                  Aleatoriedade total • {selectedDifficulty === "challenger" ? "Modo Às Cegas Ativo" : "Notas OVR Abertas"}
                </span>
              </div>
            </div>
          </div>

          {/* Recent Runs History */}
          <div className="lol-frame border border-lol-gold-500/40 rounded-2xl p-6 shadow-xl space-y-4 relative overflow-hidden">
            <div className="lol-corner-tl" />
            <div className="lol-corner-tr" />
            <div className="lol-corner-bl" />
            <div className="lol-corner-br" />

            <div className="flex items-center justify-between pb-3 border-b border-lol-gold-500/30">
              <h2 className="text-base sm:text-lg font-cinzel font-bold text-lol-gold flex items-center gap-2 uppercase tracking-wider">
                <svg
                  className="w-5 h-5 text-lol-gold-300"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <circle cx="12" cy="12" r="10" />
                  <polyline points="12 6 12 12 16 14" />
                </svg>
                <span>Histórico de Temporadas Anteriores</span>
              </h2>
              <span className="text-xs font-cinzel text-lol-gold-300/70">
                {recentRuns.length} temporadas registradas
              </span>
            </div>

            {recentRuns.length === 0 ? (
              <div className="py-8 text-center text-lol-gold-300/60 font-cinzel text-sm">
                Nenhum draft anterior encontrado. Comece seu primeiro draft acima!
              </div>
            ) : (
              <div className="divide-y divide-lol-gold-500/20">
                {recentRuns.map((r) => (
                  <div
                    key={r.id}
                    className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 hover:bg-lol-gold-500/10 px-3 rounded-xl transition-colors"
                  >
                    <div className="flex items-center space-x-3">
                      <span className="font-cinzel text-xs font-bold px-2 py-1 rounded bg-lol-stone-900 text-lol-gold-200 border border-lol-gold-500/40">
                        #{r.id}
                      </span>
                      <div>
                        <div className="flex items-center space-x-2">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-cinzel font-bold uppercase tracking-wider border ${
                              r.status === "DRAFTING"
                                ? "bg-lol-cyan-900/80 text-lol-cyan-200 border-lol-cyan-400/50"
                                : r.status === "ROSTER_LOCKED"
                                ? "bg-lol-gold-600/50 text-lol-gold-100 border-lol-gold-400/60"
                                : r.status === "TOURNAMENT_GROUPS"
                                ? "bg-amber-900/80 text-amber-200 border-amber-400/50"
                                : r.status === "TOURNAMENT_PLAYOFFS"
                                ? "bg-purple-900/80 text-purple-200 border-purple-400/50"
                                : r.status === "COMPLETED"
                                ? "bg-emerald-900/80 text-emerald-200 border-emerald-400/50"
                                : "bg-lol-stone-800 text-lol-gold-300/60 border-lol-stone-700"
                            }`}
                          >
                            {r.status === "DRAFTING"
                              ? "Em Andamento"
                              : r.status === "ROSTER_LOCKED"
                              ? "Elenco Fechado"
                              : r.status === "TOURNAMENT_GROUPS"
                              ? "Fase de Grupos"
                              : r.status === "TOURNAMENT_PLAYOFFS"
                              ? "Playoffs"
                              : r.status === "COMPLETED"
                              ? "Mundial Concluído"
                              : r.status}
                          </span>
                          {r.difficulty === "challenger" && (
                            <span className="px-1.5 py-0.5 rounded text-[9px] font-cinzel font-bold uppercase tracking-wider bg-cyan-950/80 text-cyan-300 border border-cyan-500/40">
                              Desafiante
                            </span>
                          )}
                        </div>
                        <span className="text-[11px] font-cinzel text-lol-gold-300/60">
                          {formatDate(r.created_at)}
                        </span>
                      </div>
                    </div>

                    <button
                      type="button"
                      disabled={actionLoading}
                      onClick={() => handleLoadRun(r.id)}
                      className="self-end sm:self-auto px-4 py-1.5 rounded-lg text-xs font-cinzel font-bold uppercase tracking-widest lol-btn-primary cursor-pointer"
                    >
                      {r.status === "DRAFTING" ? "Continuar Draft" : "Visualizar"}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* VIEW 2: ACTIVE DRAFTING RUN */}
      {run && run.status === "DRAFTING" && (
        <div className="space-y-6">
          {/* Top Compact Navigation & Status Header */}
          <div className="lol-frame border border-lol-gold-500/40 rounded-xl px-4 py-3 shadow-md flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <span className="text-xs font-cinzel font-bold uppercase tracking-wider text-lol-gold-200 bg-lol-gold-500/20 px-2.5 py-1 rounded-md border border-lol-gold-400/50">
                TEMPORADA #{run.id}
              </span>
              {run.difficulty === "challenger" ? (
                <span className="px-2 py-0.5 rounded text-[10px] font-cinzel font-bold uppercase tracking-wider bg-cyan-950/80 text-cyan-300 border border-cyan-500/40 flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
                  DESAFIANTE (DRAFT ÀS CEGAS)
                </span>
              ) : (
                <span className="px-2 py-0.5 rounded text-[10px] font-cinzel font-bold uppercase tracking-wider bg-lol-stone-850 text-lol-gold-300/80 border border-lol-stone-700">
                  NORMAL
                </span>
              )}
              <span className="text-sm font-cinzel text-lol-gold-100 font-bold hidden md:inline tracking-wider">
                Draft no Summoner&apos;s Rift
              </span>
            </div>

            <button
              type="button"
              onClick={() => {
                setRun(null);
                refreshRunsList();
              }}
              className="px-3.5 py-1.5 rounded-lg text-xs font-cinzel font-bold tracking-wider text-lol-gold-200 hover:text-white lol-btn-primary cursor-pointer"
            >
              ← Voltar ao Lobby
            </button>
          </div>

          {/* 2-Column Tactical Grid: Left = Tactical Rift Map & Lineup, Right = Reroll & Hand Pool */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Left Column (Map & Roster Slots): lg:col-span-5 */}
            <div className="lg:col-span-5 space-y-4">
              <div className="lol-frame border border-lol-gold-500/50 rounded-2xl p-4 shadow-xl flex flex-col items-center relative overflow-hidden">
                <div className="lol-corner-tl" />
                <div className="lol-corner-tr" />
                <div className="lol-corner-bl" />
                <div className="lol-corner-br" />

                <div className="w-full flex items-center justify-between mb-3 px-1">
                  <h3 className="text-xs font-cinzel font-bold uppercase tracking-widest text-lol-gold flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-lol-cyan-300 animate-ping" />
                    Summoner&apos;s Rift
                  </h3>
                  <span className="text-[11px] font-cinzel font-bold text-lol-gold-200 bg-lol-gold-500/20 px-2.5 py-0.5 rounded border border-lol-gold-400/40">
                    {run.slots.filter((s) => s.picked !== null).length}/5 Vagas
                  </span>
                </div>

                <div className="w-full max-w-[440px] aspect-square">
                  <RiftBoard
                    slots={run.slots}
                    highlightRole={highlightRole}
                    onSlotClick={(role) => {
                      setHighlightRole((prev) => (prev === role ? null : role));
                    }}
                  />
                </div>
              </div>

              {/* Roster Slots Status Bar */}
              <div className="lol-frame border border-lol-gold-500/40 rounded-xl p-3 space-y-2 shadow-md">
                <div className="text-[10px] font-cinzel font-bold uppercase tracking-widest text-lol-gold-300/80 px-1">
                  Escalação do Elenco
                </div>
                <div className="grid grid-cols-5 gap-1.5 text-center">
                  {run.slots.map((s) => {
                    const isFilled = s.picked !== null;
                    const isHighlighted = highlightRole === s.role;
                    return (
                      <div
                        key={s.role}
                        className={`p-1.5 rounded-lg border transition-all ${
                          isHighlighted
                            ? "border-lol-gold-300 bg-lol-gold-500/30 text-lol-gold-100 shadow-[0_0_10px_rgba(200,170,110,0.4)]"
                            : isFilled
                            ? "border-lol-cyan-400/50 bg-lol-cyan-900/40 text-lol-cyan-200"
                            : "border-lol-stone-700 bg-lol-stone-900/80 text-lol-gold-500/50"
                        }`}
                      >
                        <div className="text-[10px] font-cinzel font-black">
                          {s.role}
                        </div>
                        <div className="text-[11px] font-cinzel font-bold truncate">
                          {isFilled ? s.picked?.handle : "—"}
                        </div>
                        {isFilled && s.picked && (
                          <div className="text-[10px] font-cinzel font-bold text-lol-gold-200">
                            {typeof s.picked.overall === "number" ? Math.round(s.picked.overall) : "?"}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Right Column (Reroll Action Bar + Draft Hand Pool): lg:col-span-7 */}
            <div className="lg:col-span-7 space-y-4">
              {/* Stepper + Reroll Command Bar — DIRECTLY ABOVE THE CARDS */}
              <div className="lol-frame border border-lol-gold-500/50 rounded-2xl p-4 shadow-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 relative overflow-hidden">
                <div className="lol-corner-tl" />
                <div className="lol-corner-tr" />
                <div className="lol-corner-bl" />
                <div className="lol-corner-br" />

                {/* Round indicator & visual gems */}
                <div className="flex items-center space-x-3 relative z-10">
                  <div className="flex flex-col">
                    <span className="text-[9px] font-cinzel font-bold uppercase tracking-widest text-lol-gold-300/80">
                      Progresso do Draft
                    </span>
                    <h2 className="text-base sm:text-lg font-cinzel font-black text-lol-gold tracking-wide uppercase">
                      Rodada {run.round} de 5
                    </h2>
                  </div>

                  {/* 5 Runic Crystals for Rounds */}
                  <div className="flex items-center space-x-1.5 pl-3 border-l border-lol-gold-500/30">
                    {[1, 2, 3, 4, 5].map((step) => {
                      const isPast = step < run.round;
                      const isCurrent = step === run.round;
                      return (
                        <div
                          key={step}
                          className={`w-7 h-7 rounded-lg flex items-center justify-center text-[10px] font-cinzel font-bold transition-all ${
                            isPast
                              ? "bg-lol-gold-500/30 text-lol-gold-100 border border-lol-gold-300 shadow-[0_0_8px_rgba(200,170,110,0.4)]"
                              : isCurrent
                              ? "bg-lol-cyan-900/80 text-lol-cyan-100 border-2 border-lol-cyan-300 shadow-[0_0_15px_rgba(10,200,185,0.7)] animate-pulse"
                              : "bg-lol-stone-900/80 text-lol-gold-500/40 border border-lol-stone-700"
                          }`}
                          title={`Rodada ${step}`}
                        >
                          {isPast ? "✦" : step}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Re-rolls badge and button — RIGHT HERE */}
                <div className="flex items-center space-x-2.5 relative z-10">
                  <div className="px-3 py-1.5 rounded-xl bg-lol-stone-900 border border-lol-gold-500/40 flex items-center space-x-2 shadow-inner">
                    <svg
                      className="w-3.5 h-3.5 text-lol-gold-300"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <rect x="2" y="2" width="20" height="20" rx="5" ry="5" />
                      <path d="M16 8h.01" />
                      <path d="M8 8h.01" />
                      <path d="M8 16h.01" />
                      <path d="M16 16h.01" />
                      <path d="M12 12h.01" />
                    </svg>
                    <div className="flex items-baseline space-x-1.5">
                      <span className="text-[10px] uppercase font-cinzel font-bold text-lol-gold-300/70">
                        Rerolls:
                      </span>
                      <span className="text-sm font-cinzel font-black text-lol-gold-100">
                        {run.rerolls_remaining}
                      </span>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={handleReroll}
                    disabled={run.rerolls_remaining <= 0 || actionLoading}
                    className={`px-4 py-2 rounded-xl font-cinzel font-bold text-xs uppercase tracking-widest transition-all duration-200 flex items-center space-x-2 ${
                      run.rerolls_remaining > 0 && !actionLoading
                        ? "lol-btn-primary cursor-pointer"
                        : "bg-lol-stone-900 text-lol-gold-500/40 border border-lol-stone-800 cursor-not-allowed opacity-50"
                    }`}
                    title={
                      run.rerolls_remaining <= 0
                        ? "Sem re-rolls restantes para este draft"
                        : "Re-rolar a mão de cartas ofertadas"
                    }
                  >
                    <svg
                      className={`w-3.5 h-3.5 ${actionLoading ? "animate-spin" : ""}`}
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2.5"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <polyline points="23 4 23 10 17 10" />
                      <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
                    </svg>
                    <span>Re-rolar</span>
                  </button>
                </div>
              </div>

              {/* Draft Hand Component */}
              <DraftHand
                hand={run.hand || []}
                onPickCard={handlePickCard}
                onHoverRole={setHighlightRole}
                isPicking={actionLoading}
                disabled={actionLoading}
              />
            </div>
          </div>
        </div>
      )}

      {/* VIEW 3: ROSTER LOCKED RUN */}
      {run && run.status === "ROSTER_LOCKED" && (
        <div className="space-y-8">
          {/* Top navigation helper */}
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={() => {
                setRun(null);
                refreshRunsList();
              }}
              className="inline-flex items-center space-x-2 text-xs font-cinzel font-bold tracking-widest uppercase lol-btn-primary px-4 py-2 rounded-lg cursor-pointer"
            >
              <span>← Voltar ao Lobby</span>
            </button>

            <span className="text-xs font-cinzel text-lol-gold-300/70">
              Temporada #{run.id} • Elenco Finalizado
            </span>
          </div>

          {/* Center Summoner's Rift Map showing all 5 filled pedestals */}
          <div className="flex flex-col items-center justify-center">
            <RiftBoard slots={run.slots} highlightRole={null} />
          </div>

          {/* Roster Locked Full Analysis and Actions */}
          <RosterLockedView
            run={run}
            onNewRun={() => {
              setRun(null);
              refreshRunsList();
            }}
            onStartTournament={handleStartTournament}
            startingTournament={startingTournament}
          />
        </div>
      )}

      {/* VIEW 4: TOURNAMENT RUN */}
      {run &&
        (run.status === "TOURNAMENT_GROUPS" ||
          run.status === "TOURNAMENT_PLAYOFFS" ||
          run.status === "COMPLETED") &&
        tournament && (
          <TournamentDashboard
            run={run}
            initialTournament={tournament}
            onNewRun={handleStartRun}
            onBackToLobby={() => {
              setRun(null);
              setTournament(null);
              refreshRunsList();
            }}
            onRunUpdated={(updated) => {
              setRun(updated);
              refreshRunsList();
            }}
          />
        )}
    </div>
  );
}
