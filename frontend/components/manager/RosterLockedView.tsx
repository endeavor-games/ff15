"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { Run, Card, Role } from "@/lib/types";
import { PlayerCard, RoleIcon, ROLE_ACRONYMS, ROLE_LABELS, getCardTier } from "./PlayerCard";

export interface RosterLockedViewProps {
  run: Run;
  onNewRun: () => void;
  onSimulateMatch?: () => void;
}

const ORDERED_ROLES: Role[] = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];

export function RosterLockedView({
  run,
  onNewRun,
  onSimulateMatch,
}: RosterLockedViewProps) {
  const router = useRouter();

  // Extract ordered starters
  const starters = ORDERED_ROLES.map((role) => {
    const slot = run.slots.find((s) => s.role === role);
    return {
      role,
      card: slot?.picked || null,
    };
  });

  const pickedCards = starters
    .map((s) => s.card)
    .filter((c): c is Card => c !== null);

  // 1. Average overall
  const avgOverall =
    pickedCards.length > 0
      ? (
          pickedCards.reduce((acc, c) => acc + c.overall, 0) /
          pickedCards.length
        ).toFixed(1)
      : "0.0";

  // 2. Top Overall / MVP
  const mvpCard =
    pickedCards.length > 0
      ? [...pickedCards].sort((a, b) => b.overall - a.overall)[0]
      : null;

  // 3. Synergy analysis (Team and Region clustering)
  const teamCounts: Record<string, number> = {};
  const regionCounts: Record<string, number> = {};

  pickedCards.forEach((c) => {
    teamCounts[c.team_name] = (teamCounts[c.team_name] || 0) + 1;
    regionCounts[c.region_code] = (regionCounts[c.region_code] || 0) + 1;
  });

  const sharedTeams = Object.entries(teamCounts)
    .filter(([_, count]) => count > 1)
    .map(([team, count]) => `${count}x ${team}`);

  const sharedRegions = Object.entries(regionCounts)
    .filter(([_, count]) => count > 1)
    .map(([reg, count]) => `${count}x ${reg}`);

  const maxSharedTeam = Math.max(0, ...Object.values(teamCounts));
  const maxSharedRegion = Math.max(0, ...Object.values(regionCounts));

  let synergyLabel = "Básica";
  let synergyColor = "text-slate-300 border-slate-700 bg-slate-800/70";
  if (maxSharedTeam >= 3 || (maxSharedTeam >= 2 && maxSharedRegion >= 3)) {
    synergyLabel = "Excelente";
    synergyColor = "text-amber-300 border-amber-500/40 bg-amber-950/50 glow-gold-sm";
  } else if (maxSharedTeam >= 2 || maxSharedRegion >= 3) {
    synergyLabel = "Boa";
    synergyColor = "text-cyan-300 border-cyan-500/40 bg-cyan-950/50 glow-cyan-sm";
  }

  const handleSimulateClick = () => {
    if (onSimulateMatch) {
      onSimulateMatch();
    } else {
      router.push("/simulation");
    }
  };

  return (
    <div className="w-full bg-slate-900/90 backdrop-blur-md border border-amber-500/30 rounded-2xl p-6 sm:p-8 shadow-2xl space-y-8">
      {/* Header with Hextech Golden styling */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-6 border-b border-amber-500/20">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-amber-500/20 to-amber-600/10 border border-amber-400/50 flex items-center justify-center glow-gold-sm">
            <svg
              className="w-6 h-6 text-amber-400"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
              <path d="M7 11V7a5 5 0 0 1 10 0v4" />
            </svg>
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h2 className="text-2xl sm:text-3xl font-black tracking-tight text-white">
                Elenco Completo
              </h2>
              <span className="px-2.5 py-0.5 rounded-md text-xs font-bold uppercase tracking-wider bg-amber-500/20 border border-amber-400/40 text-amber-300">
                Roster Locked
              </span>
            </div>
            <p className="text-sm text-slate-400 mt-0.5">
              Seu quinteto titular está escalado e pronto para competir nos campos da justiça.
            </p>
          </div>
        </div>

        {/* Seed Info Badge */}
        <div className="self-start sm:self-auto flex items-center space-x-2 text-xs font-mono text-slate-400 bg-slate-950/80 px-3 py-1.5 rounded-lg border border-slate-800">
          <span>RUN #{run.id}</span>
          <span>•</span>
          <span>SEED: {run.seed}</span>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 sm:gap-6">
        {/* Metric 1: Average Overall */}
        <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-4 sm:p-5 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-cyan-950/60 border border-cyan-500/30 flex items-center justify-center text-cyan-400 flex-shrink-0">
            <svg
              className="w-6 h-6"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
          </div>
          <div>
            <span className="text-xs uppercase font-bold text-slate-400 tracking-wider">
              Média Geral do Quinteto
            </span>
            <div className="flex items-baseline space-x-2 mt-0.5">
              <span className="text-2xl sm:text-3xl font-black text-cyan-300 text-glow-cyan">
                {avgOverall}
              </span>
              <span className="text-xs text-slate-400">/ 100</span>
            </div>
          </div>
        </div>

        {/* Metric 2: MVP / Top Overall */}
        <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-4 sm:p-5 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-amber-950/60 border border-amber-500/30 flex items-center justify-center text-amber-400 flex-shrink-0">
            <svg
              className="w-6 h-6"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
            </svg>
          </div>
          <div className="min-w-0">
            <span className="text-xs uppercase font-bold text-slate-400 tracking-wider">
              Destaque MVP
            </span>
            {mvpCard ? (
              <div className="flex items-center space-x-2 mt-0.5 truncate">
                <span className="text-lg sm:text-xl font-black text-amber-300 text-glow-gold truncate">
                  {mvpCard.handle}
                </span>
                <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-400/40">
                  {ROLE_ACRONYMS[mvpCard.role]} • {Math.round(mvpCard.overall)}
                </span>
              </div>
            ) : (
              <p className="text-sm text-slate-500 mt-0.5">—</p>
            )}
          </div>
        </div>

        {/* Metric 3: Chemistry / Synergy Preview */}
        <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-4 sm:p-5 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-purple-950/60 border border-purple-500/30 flex items-center justify-center text-purple-400 flex-shrink-0">
            <svg
              className="w-6 h-6"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M10 2v7.31" />
              <path d="M14 9.3V2" />
              <path d="M8.5 2h7" />
              <path d="M14 9.3a6.5 6.5 0 1 1-4 0" />
              <path d="M5.52 16h12.96" />
            </svg>
          </div>
          <div className="min-w-0">
            <div className="flex items-center space-x-2">
              <span className="text-xs uppercase font-bold text-slate-400 tracking-wider">
                Química / Sinergia
              </span>
              <span
                className={`px-1.5 py-0.2 rounded text-[10px] font-bold uppercase border ${synergyColor}`}
              >
                {synergyLabel}
              </span>
            </div>
            <div className="text-xs text-slate-300 mt-1 truncate">
              {sharedTeams.length > 0
                ? sharedTeams.join(", ")
                : sharedRegions.length > 0
                ? sharedRegions.join(", ")
                : "Sem vínculos diretos de time"}
            </div>
            {sharedRegions.length > 0 && sharedTeams.length > 0 && (
              <div className="text-[11px] text-slate-400 truncate mt-0.5">
                Regiões: {sharedRegions.join(", ")}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Starters Grid: 5 Starters */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
          <span>Titulares Escalados</span>
          <span className="text-xs font-normal text-slate-500">
            ({pickedCards.length} de 5 posições preenchidas)
          </span>
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {starters.map(({ role, card }) => {
            if (!card) {
              return (
                <div
                  key={role}
                  className="rounded-xl border border-dashed border-slate-800 bg-slate-950/40 p-4 min-h-[220px] flex flex-col items-center justify-center text-slate-500"
                >
                  <RoleIcon role={role} className="w-8 h-8 mb-2 opacity-50" />
                  <span className="text-xs font-bold uppercase">
                    {ROLE_LABELS[role]} ({ROLE_ACRONYMS[role]})
                  </span>
                  <span className="text-[11px] text-slate-600 mt-1">
                    Vaga não preenchida
                  </span>
                </div>
              );
            }

            const tier = getCardTier(card.overall);
            const isMvp = mvpCard?.player_season_id === card.player_season_id;

            return (
              <div key={role} className="flex flex-col relative group">
                {/* MVP ribbon */}
                {isMvp && (
                  <div className="absolute -top-2.5 left-1/2 -translate-x-1/2 z-20 px-2 py-0.5 rounded-full text-[9px] font-black uppercase tracking-wider bg-amber-400 text-slate-950 shadow-md">
                    MVP
                  </div>
                )}
                <div className="w-full flex justify-center">
                  <PlayerCard card={card} size="normal" selected={isMvp} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="pt-4 border-t border-slate-800/80 flex flex-col sm:flex-row items-center justify-end gap-3 sm:gap-4">
        {/* Simulate match CTA */}
        <button
          type="button"
          onClick={handleSimulateClick}
          className="w-full sm:w-auto px-6 py-3 rounded-xl font-extrabold text-sm tracking-wider uppercase transition-all duration-200 bg-gradient-to-r from-amber-500 via-amber-400 to-yellow-500 hover:brightness-110 text-slate-950 shadow-[0_0_15px_rgba(200,170,110,0.35)] hover:shadow-[0_0_20px_rgba(200,170,110,0.5)] active:scale-[0.98] flex items-center justify-center space-x-2 cursor-pointer"
        >
          <svg
            className="w-4 h-4"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <polygon points="5 3 19 12 5 21 5 3" />
          </svg>
          <span>Simular Partida Teste</span>
        </button>

        {/* Start new draft CTA */}
        <button
          type="button"
          onClick={onNewRun}
          className="w-full sm:w-auto px-6 py-3 rounded-xl font-bold text-sm tracking-wider uppercase transition-all duration-200 bg-slate-800/80 hover:bg-slate-700/80 text-slate-200 border border-slate-700 hover:border-slate-600 active:scale-[0.98] flex items-center justify-center space-x-2 cursor-pointer"
        >
          <svg
            className="w-4 h-4 text-slate-400"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <polyline points="23 4 23 10 17 10" />
            <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
          </svg>
          <span>Iniciar Novo Draft</span>
        </button>
      </div>
    </div>
  );
}

export default RosterLockedView;
