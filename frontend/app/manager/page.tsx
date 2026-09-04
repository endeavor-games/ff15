"use client";

import React, { useEffect, useState, useCallback } from "react";
import { api, ApiError } from "@/lib/api";
import { Run, RunSummary, Role } from "@/lib/types";
import { RiftBoard } from "@/components/manager/RiftBoard";
import { DraftHand } from "@/components/manager/DraftHand";
import { RosterLockedView } from "@/components/manager/RosterLockedView";

export default function ManagerPage() {
  const [run, setRun] = useState<Run | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [actionLoading, setActionLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [highlightRole, setHighlightRole] = useState<Role | null>(null);
  const [recentRuns, setRecentRuns] = useState<RunSummary[]>([]);
  const [seedInput, setSeedInput] = useState<string>("");

  // Load runs on mount
  const loadInitialState = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const runsList = await api.listRuns();
      setRecentRuns(runsList);

      // Check if there is an active DRAFTING run
      const activeDraft = runsList.find((r) => r.status === "DRAFTING");
      if (activeDraft) {
        const fullRun = await api.getRun(activeDraft.id);
        setRun(fullRun);
      } else {
        setRun(null);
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

  // Start new run
  const handleStartRun = async (seedValue?: number | null) => {
    setActionLoading(true);
    setError(null);
    try {
      const newRun = await api.startRun(seedValue);
      setRun(newRun);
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

  // Load specific run from recent list
  const handleLoadRun = async (runId: number) => {
    setActionLoading(true);
    setError(null);
    try {
      const loaded = await api.getRun(runId);
      setRun(loaded);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 404) {
        setError(
          "Esta sessão de draft não foi encontrada no servidor (o banco de dados foi atualizado)."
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
          : "Erro ao carregar run selecionada.";
      setError(message);
    } finally {
      setActionLoading(false);
    }
  };

  // Format date helper
  const formatDate = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return date.toLocaleDateString("pt-BR", {
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return isoString;
    }
  };

  // Initial loading state
  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8 min-h-[60vh]">
        <div className="relative flex items-center justify-center w-16 h-16 mb-4">
          <div className="absolute inset-0 rounded-full border-4 border-amber-500/20 border-t-amber-400 animate-spin" />
          <svg
            className="w-7 h-7 text-amber-400 animate-pulse"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <polygon points="12 2 2 8.5 4 15.5 12 22 20 15.5 22 8.5 12 2" />
          </svg>
        </div>
        <p className="text-slate-300 font-semibold tracking-wide">
          Carregando Modo Manager...
        </p>
        <p className="text-xs text-slate-500 mt-1 font-mono">
          Consultando estado da temporada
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
          className="flex items-center justify-between p-4 rounded-xl bg-rose-950/80 border border-rose-500/50 text-rose-200 shadow-lg animate-in fade-in duration-200"
        >
          <div className="flex items-center space-x-3">
            <svg
              className="w-5 h-5 text-rose-400 flex-shrink-0"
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
            className="p-1 rounded-md text-rose-300 hover:text-white hover:bg-rose-900/60 transition-colors"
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
          <div className="relative overflow-hidden rounded-3xl border border-slate-800 bg-gradient-to-b from-slate-900 via-slate-950 to-slate-900 p-8 sm:p-12 shadow-2xl text-center">
            {/* Hextech subtle glow background */}
            <div className="absolute -top-24 left-1/2 -translate-x-1/2 w-96 h-96 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />
            <div className="absolute -bottom-24 left-1/2 -translate-x-1/2 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />

            <div className="relative z-10 max-w-2xl mx-auto space-y-4">
              <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-amber-500/10 text-amber-300 border border-amber-500/30">
                <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
                <span>Modo Manager • Temporada Competitiva</span>
              </div>

              <h1 className="text-3xl sm:text-5xl font-black tracking-tight text-white">
                Monte seu Quinteto no{" "}
                <span className="bg-gradient-to-r from-amber-300 via-yellow-400 to-amber-500 bg-clip-text text-transparent">
                  Summoner&apos;s Rift
                </span>
              </h1>

              <p className="text-sm sm:text-base text-slate-300">
                Escolha 5 pro-players em um draft estratégico por rodadas. Administre
                re-rolls, harmonize química de equipes e prepare-se para disputar as ligas.
              </p>

              {/* Start Run Form */}
              <div className="pt-6 flex flex-col sm:flex-row items-center justify-center gap-3 max-w-md mx-auto">
                <div className="relative w-full sm:w-48">
                  <input
                    type="number"
                    placeholder="Seed opcional"
                    value={seedInput}
                    onChange={(e) => setSeedInput(e.target.value)}
                    className="w-full px-4 py-3 rounded-xl bg-slate-900 border border-slate-700 text-white placeholder-slate-500 text-sm font-mono focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400 transition-colors"
                  />
                </div>

                <button
                  type="button"
                  disabled={actionLoading}
                  onClick={() => {
                    const parsed = seedInput.trim() !== "" ? parseInt(seedInput, 10) : null;
                    handleStartRun(isNaN(parsed as number) ? null : parsed);
                  }}
                  className="w-full sm:w-auto px-6 py-3 rounded-xl font-black text-sm uppercase tracking-wider transition-all duration-200 bg-gradient-to-r from-amber-500 via-amber-400 to-yellow-500 hover:brightness-110 text-slate-950 shadow-[0_0_15px_rgba(200,170,110,0.4)] hover:shadow-[0_0_20px_rgba(200,170,110,0.6)] active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2 cursor-pointer"
                >
                  {actionLoading ? (
                    <span>Iniciando...</span>
                  ) : (
                    <>
                      <span>Começar Draft</span>
                      <svg
                        className="w-4 h-4"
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
              </div>
            </div>
          </div>

          {/* Recent Runs History */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h2 className="text-base sm:text-lg font-bold text-white flex items-center gap-2">
                <svg
                  className="w-5 h-5 text-amber-400"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <circle cx="12" cy="12" r="10" />
                  <polyline points="12 6 12 12 16 14" />
                </svg>
                <span>Histórico de Drafts Recentes</span>
              </h2>
              <span className="text-xs text-slate-400 font-mono">
                {recentRuns.length} temporadas registradas
              </span>
            </div>

            {recentRuns.length === 0 ? (
              <div className="py-8 text-center text-slate-400 text-sm">
                Nenhum draft anterior encontrado. Comece seu primeiro draft acima!
              </div>
            ) : (
              <div className="divide-y divide-slate-800/60">
                {recentRuns.map((r) => (
                  <div
                    key={r.id}
                    className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 hover:bg-slate-800/30 px-3 rounded-xl transition-colors"
                  >
                    <div className="flex items-center space-x-3">
                      <span className="font-mono text-xs font-bold px-2 py-1 rounded bg-slate-800 text-slate-300 border border-slate-700">
                        #{r.id}
                      </span>
                      <div>
                        <div className="flex items-center space-x-2">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider border ${
                              r.status === "DRAFTING"
                                ? "bg-cyan-950/70 text-cyan-300 border-cyan-500/40"
                                : r.status === "ROSTER_LOCKED"
                                ? "bg-amber-950/70 text-amber-300 border-amber-500/40"
                                : "bg-slate-800 text-slate-400 border-slate-700"
                            }`}
                          >
                            {r.status === "DRAFTING"
                              ? "Em Andamento"
                              : r.status === "ROSTER_LOCKED"
                              ? "Elenco Fechado"
                              : r.status}
                          </span>
                          <span className="text-xs font-mono text-slate-400">
                            Seed: {r.seed}
                          </span>
                        </div>
                        <span className="text-[11px] text-slate-500">
                          {formatDate(r.created_at)}
                        </span>
                      </div>
                    </div>

                    <button
                      type="button"
                      disabled={actionLoading}
                      onClick={() => handleLoadRun(r.id)}
                      className="self-end sm:self-auto px-3.5 py-1.5 rounded-lg text-xs font-bold uppercase tracking-wider bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 hover:border-slate-600 transition-colors cursor-pointer"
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
          <div className="bg-slate-900/80 backdrop-blur border border-slate-800 rounded-xl px-4 py-3 shadow-md flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <span className="text-xs font-mono font-bold uppercase tracking-wider text-amber-400 bg-amber-500/10 px-2.5 py-1 rounded-md border border-amber-500/30">
                RUN #{run.id}
              </span>
              <span className="text-sm text-slate-300 font-bold hidden sm:inline">
                Draft no Summoner&apos;s Rift
              </span>
              <span className="text-xs text-slate-500 font-mono hidden md:inline">
                Seed: {run.seed}
              </span>
            </div>

            <button
              type="button"
              onClick={() => {
                setRun(null);
                refreshRunsList();
              }}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition-colors border border-slate-700 cursor-pointer"
            >
              ← Voltar ao Lobby
            </button>
          </div>

          {/* 2-Column Tactical Grid: Left = Tactical Rift Map & Lineup, Right = Reroll & Hand Pool */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Left Column (Map & Roster Slots): lg:col-span-5 */}
            <div className="lg:col-span-5 space-y-4">
              <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-4 shadow-xl flex flex-col items-center">
                <div className="w-full flex items-center justify-between mb-3 px-1">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping" />
                    Summoner&apos;s Rift
                  </h3>
                  <span className="text-[11px] font-mono font-semibold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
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
              <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-3 space-y-2 shadow-md">
                <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400 px-1">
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
                            ? "border-amber-400 bg-amber-500/20 text-amber-200 shadow-[0_0_8px_rgba(200,170,110,0.3)]"
                            : isFilled
                            ? "border-emerald-500/40 bg-emerald-950/30 text-emerald-300"
                            : "border-slate-800 bg-slate-950/40 text-slate-500"
                        }`}
                      >
                        <div className="text-[10px] font-mono font-extrabold">
                          {s.role}
                        </div>
                        <div className="text-[11px] font-bold truncate">
                          {isFilled ? s.picked?.handle : "—"}
                        </div>
                        {isFilled && s.picked && (
                          <div className="text-[10px] font-mono text-slate-400 font-semibold">
                            {s.picked.overall}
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
              <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                {/* Round indicator & visual dots */}
                <div className="flex items-center space-x-3">
                  <div className="flex flex-col">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-amber-400">
                      Progresso do Draft
                    </span>
                    <h2 className="text-base sm:text-lg font-black text-white">
                      Rodada {run.round} de 5
                    </h2>
                  </div>

                  {/* Progress Steps / Dots */}
                  <div className="flex items-center space-x-1.5 pl-3 border-l border-slate-800">
                    {[1, 2, 3, 4, 5].map((step) => {
                      const isPast = step < run.round;
                      const isCurrent = step === run.round;
                      return (
                        <div
                          key={step}
                          className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold transition-all ${
                            isPast
                              ? "bg-amber-400 text-slate-950 font-black shadow-[0_0_6px_rgba(200,170,110,0.5)]"
                              : isCurrent
                              ? "bg-amber-950 text-amber-300 border-2 border-amber-400 ring-2 ring-amber-400/20 animate-pulse"
                              : "bg-slate-800 text-slate-500 border border-slate-700"
                          }`}
                          title={`Rodada ${step}`}
                        >
                          {isPast ? "✓" : step}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Re-rolls badge and button — RIGHT HERE */}
                <div className="flex items-center space-x-2.5">
                  <div className="px-3 py-1.5 rounded-xl bg-slate-950 border border-amber-500/30 flex items-center space-x-2 shadow-inner">
                    <svg
                      className="w-3.5 h-3.5 text-amber-400"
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
                    <div className="flex items-baseline space-x-1">
                      <span className="text-[10px] uppercase font-bold text-slate-400">
                        Rerolls:
                      </span>
                      <span className="text-sm font-black text-amber-300">
                        {run.rerolls_remaining}
                      </span>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={handleReroll}
                    disabled={run.rerolls_remaining <= 0 || actionLoading}
                    className={`px-4 py-2 rounded-xl font-bold text-xs uppercase tracking-wider transition-all duration-200 flex items-center space-x-2 shadow-md ${
                      run.rerolls_remaining > 0 && !actionLoading
                        ? "bg-gradient-to-r from-amber-500 to-yellow-500 hover:brightness-110 text-slate-950 shadow-amber-500/20 active:scale-[0.98] cursor-pointer"
                        : "bg-slate-800 text-slate-500 border border-slate-700 cursor-not-allowed opacity-60"
                    }`}
                    title={
                      run.rerolls_remaining <= 0
                        ? "Sem re-rolls restantes para esta run"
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
                    <span>Re-rolar Mão</span>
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
              className="inline-flex items-center space-x-2 text-xs font-semibold text-slate-400 hover:text-slate-200 transition-colors bg-slate-900/60 border border-slate-800 px-3 py-1.5 rounded-lg cursor-pointer"
            >
              <span>← Voltar ao Lobby</span>
            </button>

            <span className="text-xs font-mono text-slate-500">
              Run #{run.id} • Concluída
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
          />
        </div>
      )}
    </div>
  );
}
