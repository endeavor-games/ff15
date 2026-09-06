"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { Run, Card, Role } from "@/lib/types";
import { PlayerCard, RoleIcon, ROLE_ACRONYMS, ROLE_LABELS } from "./PlayerCard";

export interface RosterLockedViewProps {
  run: Run;
  onNewRun: () => void;
  onSimulateMatch?: () => void;
  onStartTournament?: () => void;
  startingTournament?: boolean;
}

const ORDERED_ROLES: Role[] = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];

export function RosterLockedView({
  run,
  onNewRun,
  onSimulateMatch,
  onStartTournament,
  startingTournament = false,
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
          pickedCards.reduce((acc, c) => acc + (c.overall ?? 0), 0) /
          pickedCards.length
        ).toFixed(1)
      : "0.0";

  // 2. Top Overall / MVP
  const mvpCard =
    pickedCards.length > 0
      ? [...pickedCards].sort((a, b) => (b.overall ?? 0) - (a.overall ?? 0))[0]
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
    <div className="w-full lol-frame border-2 border-lol-gold-500/80 rounded-3xl p-6 sm:p-10 shadow-[0_0_40px_rgba(0,0,0,0.9)] space-y-8 relative overflow-hidden">
      {/* Corner filigree brackets */}
      <div className="lol-corner-tl" />
      <div className="lol-corner-tr" />
      <div className="lol-corner-bl" />
      <div className="lol-corner-br" />

      {/* Header with LoL Golden styling */}
      <div className="relative z-10 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-6 border-b border-lol-gold-500/30">
        <div className="flex items-center space-x-4">
          <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-lol-gold-500/30 via-lol-stone-900 to-lol-stone-850 border border-lol-gold-400 flex items-center justify-center shadow-[0_0_15px_rgba(200,170,110,0.4)]">
            <svg
              className="w-7 h-7 text-lol-gold-300"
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
            <div className="flex items-center space-x-3">
              <h2 className="text-2xl sm:text-3xl font-cinzel font-black tracking-widest text-lol-gold uppercase">
                Elenco Completo
              </h2>
              <span className="px-2.5 py-0.5 rounded-md text-xs font-cinzel font-bold uppercase tracking-wider bg-lol-gold-500/20 border border-lol-gold-400/50 text-lol-gold-200">
                Roster Fechado
              </span>
            </div>
            <p className="text-sm font-cinzel text-lol-gold-300/80 mt-1 tracking-wide">
              Seu quinteto titular está escalado e pronto para competir nos campos da justiça.
            </p>
          </div>
        </div>

        {/* Season Info Badge (No Seed!) */}
        <div className="self-start sm:self-auto flex items-center space-x-2 text-xs font-cinzel font-bold text-lol-gold-200 bg-lol-stone-900 px-3.5 py-1.5 rounded-lg border border-lol-gold-500/40 shadow-inner">
          <span>TEMPORADA #{run.id}</span>
          <span>•</span>
          <span className="text-lol-cyan-300">5 PRO-PLAYERS</span>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="relative z-10 grid grid-cols-1 md:grid-cols-3 gap-4 sm:gap-6">
        {/* Metric 1: Average Overall */}
        <div className="lol-frame border border-lol-gold-500/40 rounded-xl p-4 sm:p-5 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-lol-cyan-900/60 border border-lol-cyan-400/40 flex items-center justify-center text-lol-cyan-300 flex-shrink-0 shadow-[0_0_12px_rgba(10,200,185,0.3)]">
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
            <span className="text-xs uppercase font-cinzel font-bold text-lol-gold-300/70 tracking-widest">
              Média Geral do Quinteto
            </span>
            <div className="flex items-baseline space-x-2 mt-0.5">
              <span className="text-2xl sm:text-3xl font-cinzel font-black text-lol-cyan drop-shadow-[0_0_10px_rgba(10,200,185,0.7)]">
                {avgOverall}
              </span>
              <span className="text-xs font-cinzel text-lol-gold-300/60">/ 100</span>
            </div>
          </div>
        </div>

        {/* Metric 2: MVP / Top Overall */}
        <div className="lol-frame border border-lol-gold-500/40 rounded-xl p-4 sm:p-5 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-lol-gold-500/30 border border-lol-gold-400/40 flex items-center justify-center text-lol-gold-300 flex-shrink-0 shadow-[0_0_12px_rgba(200,170,110,0.3)]">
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
            <span className="text-xs uppercase font-cinzel font-bold text-lol-gold-300/70 tracking-widest">
              Destaque MVP
            </span>
            {mvpCard ? (
              <div className="flex items-center space-x-2 mt-0.5 truncate">
                <span className="text-lg sm:text-xl font-cinzel font-black text-lol-gold truncate">
                  {mvpCard.handle}
                </span>
                <span className="px-1.5 py-0.5 rounded text-[10px] font-cinzel font-bold bg-lol-gold-500/30 text-lol-gold-100 border border-lol-gold-400/50">
                  {ROLE_ACRONYMS[mvpCard.role]} • {Math.round(mvpCard.overall ?? 0)}
                </span>
              </div>
            ) : (
              <p className="text-sm font-cinzel text-lol-gold-500 mt-0.5">—</p>
            )}
          </div>
        </div>

        {/* Metric 3: Chemistry / Synergy Preview */}
        <div className="lol-frame border border-lol-gold-500/40 rounded-xl p-4 sm:p-5 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-purple-950/60 border border-purple-500/40 flex items-center justify-center text-purple-300 flex-shrink-0 shadow-[0_0_12px_rgba(168,85,247,0.3)]">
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
              <span className="text-xs uppercase font-cinzel font-bold text-lol-gold-300/70 tracking-widest">
                Química / Sinergia
              </span>
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-cinzel font-bold uppercase border ${synergyColor}`}
              >
                {synergyLabel}
              </span>
            </div>
            <div className="text-xs font-cinzel text-lol-gold-200 mt-1 truncate">
              {sharedTeams.length > 0
                ? sharedTeams.join(", ")
                : sharedRegions.length > 0
                ? sharedRegions.join(", ")
                : "Sem vínculos diretos de time"}
            </div>
            {sharedRegions.length > 0 && sharedTeams.length > 0 && (
              <div className="text-[11px] font-cinzel text-lol-gold-300/70 truncate mt-0.5">
                Regiões: {sharedRegions.join(", ")}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Starters Grid: 5 Starters */}
      <div className="relative z-10 space-y-3">
        <h3 className="text-sm font-cinzel font-bold uppercase tracking-widest text-lol-gold-300 flex items-center gap-2">
          <span>Titulares Escalados</span>
          <span className="text-xs font-normal text-lol-gold-400/60">
            ({pickedCards.length} de 5 posições preenchidas)
          </span>
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {starters.map(({ role, card }) => {
            if (!card) {
              return (
                <div
                  key={role}
                  className="rounded-xl border border-dashed border-lol-stone-700 bg-lol-stone-900/60 p-4 min-h-[220px] flex flex-col items-center justify-center text-lol-gold-500/50"
                >
                  <RoleIcon role={role} className="w-8 h-8 mb-2 opacity-50" />
                  <span className="text-xs font-cinzel font-bold uppercase">
                    {ROLE_LABELS[role]} ({ROLE_ACRONYMS[role]})
                  </span>
                  <span className="text-[11px] font-cinzel text-lol-gold-500/40 mt-1">
                    Vaga não preenchida
                  </span>
                </div>
              );
            }

            const isMvp = mvpCard?.player_season_id === card.player_season_id;

            return (
              <div key={role} className="flex flex-col relative group">
                {/* MVP ribbon */}
                {isMvp && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2 z-20 px-3 py-0.5 rounded-full text-[9px] font-cinzel font-black uppercase tracking-widest bg-lol-gold-400 text-lol-stone-950 shadow-[0_0_10px_rgba(200,170,110,0.8)] border border-lol-gold-200">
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
      <div className="relative z-10 pt-6 border-t border-lol-gold-500/30 flex flex-col sm:flex-row items-center justify-end gap-4">
        {/* Start new draft CTA */}
        <button
          type="button"
          onClick={onNewRun}
          className="w-full sm:w-auto px-6 py-3.5 rounded-xl font-cinzel font-bold text-xs tracking-wider uppercase text-slate-300 hover:text-white bg-lol-stone-800/80 hover:bg-lol-stone-700/80 border border-lol-stone-600 transition-colors active:scale-[0.98] flex items-center justify-center space-x-2 cursor-pointer"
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

        {/* Start Tournament CTA */}
        {onStartTournament && (
          <button
            type="button"
            disabled={startingTournament}
            onClick={onStartTournament}
            className="w-full sm:w-auto px-8 py-3.5 rounded-xl font-cinzel font-black text-sm tracking-widest uppercase lol-btn-gold active:scale-[0.98] flex items-center justify-center space-x-2 cursor-pointer shadow-[0_0_25px_rgba(200,170,110,0.6)] animate-pulse hover:animate-none"
          >
            <svg
              className="w-5 h-5 text-lol-stone-950"
              viewBox="0 0 24 24"
              fill="currentColor"
            >
              <path d="M12 2l2.4 7.2h7.6l-6.1 4.5 2.3 7.3-6.2-4.6-6.2 4.6 2.3-7.3-6.1-4.5h7.6z" />
            </svg>
            <span>
              {startingTournament
                ? "Preparando Torneio..."
                : "Iniciar Mundial dos Campeões 🏆"}
            </span>
          </button>
        )}
      </div>
    </div>
  );
}

export default RosterLockedView;
