"use client";

import React, { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Run, Tournament, TournamentMatch } from "@/lib/types";
import { GroupStageView } from "./GroupStageView";
import { TournamentBracketView } from "./TournamentBracketView";
import { MatchResultModal } from "./MatchResultModal";

export interface TournamentDashboardProps {
  run: Run;
  initialTournament: Tournament;
  onNewRun: () => void;
  onBackToLobby: () => void;
  onRunUpdated?: (run: Run) => void;
}

export function TournamentDashboard({
  run,
  initialTournament,
  onNewRun,
  onBackToLobby,
  onRunUpdated,
}: TournamentDashboardProps) {
  const [tournament, setTournament] = useState<Tournament>(initialTournament);
  const [activeTab, setActiveTab] = useState<"groups" | "playoffs">(
    tournament.current_phase === "GROUPS" ? "groups" : "playoffs"
  );
  const [loadingRound, setLoadingRound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedMatch, setSelectedMatch] = useState<TournamentMatch | null>(
    null
  );
  const [showMatchModal, setShowMatchModal] = useState(false);

  const phase = tournament.current_phase;
  const isGroups = phase === "GROUPS";
  const isCompleted = phase === "COMPLETED";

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

  const handlePlayRound = async () => {
    if (isCompleted) {
      onNewRun();
      return;
    }

    setLoadingRound(true);
    setError(null);
    try {
      const res = await api.playTournamentRound(run.id);
      setTournament(res.tournament);

      // Se passou para playoffs, alternar aba automaticamente
      if (res.tournament.current_phase !== "GROUPS" && isGroups) {
        setActiveTab("playoffs");
      }

      // Se houve partida do usuário nesta rodada, exibir modal narrativo
      if (res.last_user_match) {
        setSelectedMatch(res.last_user_match);
        setShowMatchModal(true);
      }

      // Atualizar status da run no pai
      if (onRunUpdated) {
        const fullRun = await api.getRun(run.id);
        onRunUpdated(fullRun);
      }
    } catch (err: unknown) {
      const message =
        err instanceof ApiError
          ? err.message
          : err instanceof Error
          ? err.message
          : "Erro ao simular a rodada.";
      setError(message);
    } finally {
      setLoadingRound(false);
    }
  };

  const getActionLabel = () => {
    if (loadingRound) return "Simulando Partidas...";
    if (isCompleted) return "Iniciar Nova Temporada 🏆";
    if (isGroups) {
      return `Simular Rodada ${tournament.current_round} (MD1) ⚔️`;
    }
    if (phase === "QUARTERS") return "Disputar Quartas de Final (MD3) ⚔️";
    if (phase === "SEMIS") return "Disputar Semifinais (MD3) ⚔️";
    if (phase === "FINALS") return "Disputar Grande Final (MD5) 🏆";
    return "Avançar Torneio";
  };

  return (
    <div className="space-y-8">
      {/* Notificação de Erro */}
      {error && (
        <div className="p-4 rounded-xl bg-lol-red-900/80 border border-lol-red-400/60 text-lol-red-200 font-cinzel text-sm flex items-center justify-between">
          <span>{error}</span>
          <button
            type="button"
            onClick={() => setError(null)}
            className="text-xs uppercase font-bold hover:underline"
          >
            Fechar
          </button>
        </div>
      )}

      {/* Top Header Card: Fase atual & Ação Primária */}
      <div className="lol-frame bg-gradient-to-r from-lol-stone-900 via-lol-stone-850 to-lol-stone-900 border-2 border-lol-gold-500/70 rounded-3xl p-6 sm:p-8 shadow-[0_0_40px_rgba(0,0,0,0.8)] relative overflow-hidden">
        <div className="lol-corner-tl" />
        <div className="lol-corner-tr" />
        <div className="lol-corner-bl" />
        <div className="lol-corner-br" />

        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6 relative z-10">
          {/* Informações da Fase */}
          <div className="space-y-2">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={onBackToLobby}
                className="text-xs font-cinzel font-bold text-lol-gold-400/80 hover:text-lol-gold-200 transition-colors"
              >
                &larr; Voltar ao Menu
              </button>
              <span className="text-slate-500">•</span>
              <span className="px-2.5 py-0.5 rounded-full text-[11px] font-cinzel font-black uppercase tracking-wider bg-lol-gold-500/20 text-lol-gold-300 border border-lol-gold-400/40">
                Temporada #{run.id}
              </span>
            </div>

            <h1 className="font-cinzel text-2xl sm:text-3xl font-extrabold text-lol-gold-100 tracking-wider">
              Mundial dos Campeões
            </h1>

            <p className="text-sm text-slate-300 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-lol-gold-400 animate-ping" />
              {isGroups && (
                <span>
                  Fase de Grupos • Rodada {tournament.current_round} de 3
                </span>
              )}
              {phase === "QUARTERS" && <span>Mata-Mata • Quartas de Final</span>}
              {phase === "SEMIS" && <span>Mata-Mata • Semifinais</span>}
              {phase === "FINALS" && (
                <span className="text-lol-gold-300 font-bold">
                  Grande Decisão Mundial
                </span>
              )}
              {isCompleted && (
                <span className="text-emerald-400 font-bold">
                  Torneio Finalizado
                </span>
              )}
            </p>
          </div>

          {/* Botão de Ação Primária */}
          <div className="flex items-center gap-4">
            <button
              type="button"
              disabled={loadingRound}
              onClick={handlePlayRound}
              className={`w-full sm:w-auto px-8 py-4 rounded-xl font-cinzel font-black text-sm tracking-widest uppercase transition-all shadow-[0_0_25px_rgba(200,170,110,0.5)] active:scale-95 cursor-pointer ${
                isCompleted
                  ? "bg-gradient-to-r from-emerald-500 to-teal-400 text-lol-stone-950 hover:brightness-110"
                  : "lol-btn-gold"
              }`}
            >
              {getActionLabel()}
            </button>
          </div>
        </div>
      </div>

      {/* Navegação entre Abas (Grupos vs Playoffs) */}
      <div className="flex items-center gap-3 border-b border-lol-gold-500/30 pb-3">
        <button
          type="button"
          onClick={() => setActiveTab("groups")}
          className={`px-5 py-2.5 rounded-xl font-cinzel font-bold text-sm tracking-wider uppercase transition-all ${
            activeTab === "groups"
              ? "bg-lol-gold-500/20 text-lol-gold-200 border border-lol-gold-400 shadow-[0_0_12px_rgba(200,170,110,0.3)]"
              : "text-slate-400 hover:text-slate-200 hover:bg-lol-stone-850"
          }`}
        >
          Fase de Grupos
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("playoffs")}
          className={`px-5 py-2.5 rounded-xl font-cinzel font-bold text-sm tracking-wider uppercase transition-all relative ${
            activeTab === "playoffs"
              ? "bg-lol-gold-500/20 text-lol-gold-200 border border-lol-gold-400 shadow-[0_0_12px_rgba(200,170,110,0.3)]"
              : "text-slate-400 hover:text-slate-200 hover:bg-lol-stone-850"
          }`}
        >
          <span>Playoffs (Mata-Mata)</span>
          {!isGroups && (
            <span className="absolute -top-1 -right-1 w-2.5 h-2.5 rounded-full bg-lol-gold-400 animate-ping" />
          )}
        </button>
      </div>

      {/* Conteúdo da Aba */}
      {activeTab === "groups" ? (
        <GroupStageView
          tournament={tournament}
          onMatchClick={(match) => {
            setSelectedMatch(match);
            setShowMatchModal(true);
          }}
        />
      ) : (
        <TournamentBracketView
          tournament={tournament}
          onMatchClick={(match) => {
            setSelectedMatch(match);
            setShowMatchModal(true);
          }}
        />
      )}

      {/* Modal de Detalhes da Partida */}
      {showMatchModal && selectedMatch && (
        <MatchResultModal
          match={selectedMatch}
          teamsById={teamsById}
          onClose={() => setShowMatchModal(false)}
        />
      )}
    </div>
  );
}
