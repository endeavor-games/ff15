"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { MatchFormat, SimulatedMatch, TeamSeason } from "@/lib/types";
import { MatchViewer } from "@/components/simulation/MatchViewer";

function SimulationContent() {
  const searchParams = useSearchParams();

  const [teamSeasons, setTeamSeasons] = useState<TeamSeason[]>([]);
  const [teamAId, setTeamAId] = useState<number | null>(null);
  const [teamBId, setTeamBId] = useState<number | null>(null);
  const [matchFormat, setMatchFormat] = useState<MatchFormat>("BO3");
  const [seed, setSeed] = useState<string>("");
  const [simulatedMatch, setSimulatedMatch] = useState<SimulatedMatch | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [simulating, setSimulating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;

    async function loadData() {
      try {
        setLoading(true);
        const data = await api.listTeamSeasons();
        if (!isMounted) return;
        setTeamSeasons(data);

        // Check query params
        const qA = searchParams.get("teamA");
        const qB = searchParams.get("teamB");

        if (qA && !isNaN(Number(qA))) {
          const parsedA = Number(qA);
          if (data.some((t) => t.id === parsedA)) {
            setTeamAId(parsedA);
          }
        }
        if (qB && !isNaN(Number(qB))) {
          const parsedB = Number(qB);
          if (data.some((t) => t.id === parsedB)) {
            setTeamBId(parsedB);
          }
        }
      } catch (err: unknown) {
        if (!isMounted) return;
        const msg = err instanceof Error ? err.message : "Erro ao carregar times.";
        setError(msg);
      } finally {
        if (isMounted) setLoading(false);
      }
    }

    loadData();

    return () => {
      isMounted = false;
    };
  }, [searchParams]);

  const handleSimulate = async () => {
    if (!teamAId || !teamBId) {
      setError("Por favor, selecione os dois times para a partida.");
      return;
    }

    if (teamAId === teamBId) {
      setError("Selecione times diferentes para o Lado Azul e Lado Vermelho.");
      return;
    }

    setError(null);
    setSimulating(true);

    try {
      const parsedSeed =
        seed.trim() !== "" && !isNaN(Number(seed)) ? parseInt(seed, 10) : null;

      const result = await api.simulateMatch({
        team_season_a_id: teamAId,
        team_season_b_id: teamBId,
        match_format: matchFormat,
        seed: parsedSeed,
      });

      setSimulatedMatch(result);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Erro ao simular confronto.";
      setError(msg);
    } finally {
      setSimulating(false);
    }
  };

  const selectedTeamA = teamSeasons.find((t) => t.id === teamAId);
  const selectedTeamB = teamSeasons.find((t) => t.id === teamBId);

  const teamAName = selectedTeamA
    ? `${selectedTeamA.team_name} (${selectedTeamA.team_acronym})`
    : undefined;
  const teamBName = selectedTeamB
    ? `${selectedTeamB.team_name} (${selectedTeamB.team_acronym})`
    : undefined;

  return (
    <div className="container mx-auto max-w-5xl px-4 py-8 space-y-8">
      {/* Top Breadcrumb / Navigation */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-100 flex items-center gap-3">
            <span className="p-2 rounded-xl bg-gradient-to-br from-amber-500/20 to-amber-600/10 border border-amber-500/30 text-amber-400">
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M13 10V3L4 14h7v7l9-11h-7z"
                />
              </svg>
            </span>
            Simulador de Partidas
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Simule confrontos competitivos diretos entre times com suporte a químicas de sinergia e formatos de série.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-sm flex items-center justify-between">
          <div className="flex items-center gap-3">
            <svg className="w-5 h-5 text-rose-400 flex-shrink-0" viewBox="0 0 20 20" fill="currentColor">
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

      {loading ? (
        <div className="flex flex-col items-center justify-center p-16 space-y-4 bg-slate-900/40 border border-slate-800 rounded-2xl">
          <div className="w-10 h-10 border-4 border-amber-500/30 border-t-amber-400 rounded-full animate-spin" />
          <span className="text-sm font-mono text-slate-400">Carregando dados das equipes...</span>
        </div>
      ) : simulatedMatch ? (
        /* Results View */
        <MatchViewer
          match={simulatedMatch}
          teamAName={teamAName}
          teamBName={teamBName}
          teamAId={teamAId || undefined}
          teamBId={teamBId || undefined}
          onNewMatch={() => setSimulatedMatch(null)}
        />
      ) : (
        /* Setup / Simulation Configuration Form */
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-2xl p-6 sm:p-8 space-y-8 shadow-2xl backdrop-blur-md">
          {/* Matchups Selection: Blue vs Red */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 relative">
            {/* VS Badge in the center for desktop */}
            <div className="hidden md:flex absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-10 w-12 h-12 rounded-full bg-slate-950 border border-slate-700 items-center justify-center font-black font-mono text-xs text-amber-400 shadow-xl">
              VS
            </div>

            {/* Time Azul (Team A) */}
            <div className="bg-slate-950/60 border border-cyan-500/30 rounded-xl p-5 space-y-4 shadow-sm hover:border-cyan-500/50 transition-colors">
              <div className="flex items-center justify-between border-b border-cyan-500/20 pb-3">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-cyan-400 shadow-[0_0_8px_rgba(34,211,238,0.6)]" />
                  <h2 className="text-base font-bold text-slate-200">Lado Azul (Time A)</h2>
                </div>
                <span className="text-[10px] font-mono uppercase tracking-widest text-cyan-400 bg-cyan-950/60 px-2 py-0.5 rounded border border-cyan-500/30">
                  Primeiro Pick
                </span>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">
                  Selecione o Time
                </label>
                <select
                  value={teamAId ?? ""}
                  onChange={(e) => setTeamAId(e.target.value ? Number(e.target.value) : null)}
                  className="w-full bg-slate-900 border border-slate-700 text-slate-100 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-400 transition-colors"
                >
                  <option value="">-- Selecione uma Equipe --</option>
                  {teamSeasons.map((ts) => (
                    <option key={ts.id} value={ts.id} disabled={ts.id === teamBId}>
                      {ts.team_name} ({ts.team_acronym}) - {ts.season_name}
                    </option>
                  ))}
                </select>
              </div>

              {selectedTeamA && (
                <div className="p-3 rounded-lg bg-cyan-950/20 border border-cyan-500/20 flex items-center justify-between text-xs">
                  <span className="text-slate-300">Temporada:</span>
                  <span className="font-mono font-semibold text-cyan-300">
                    {selectedTeamA.season_name}
                  </span>
                </div>
              )}
            </div>

            {/* Time Vermelho (Team B) */}
            <div className="bg-slate-950/60 border border-rose-500/30 rounded-xl p-5 space-y-4 shadow-sm hover:border-rose-500/50 transition-colors">
              <div className="flex items-center justify-between border-b border-rose-500/20 pb-3">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-rose-400 shadow-[0_0_8px_rgba(251,113,133,0.6)]" />
                  <h2 className="text-base font-bold text-slate-200">Lado Vermelho (Time B)</h2>
                </div>
                <span className="text-[10px] font-mono uppercase tracking-widest text-rose-400 bg-rose-950/60 px-2 py-0.5 rounded border border-rose-500/30">
                  Contra-Pick
                </span>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">
                  Selecione o Time
                </label>
                <select
                  value={teamBId ?? ""}
                  onChange={(e) => setTeamBId(e.target.value ? Number(e.target.value) : null)}
                  className="w-full bg-slate-900 border border-slate-700 text-slate-100 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-rose-400 transition-colors"
                >
                  <option value="">-- Selecione uma Equipe --</option>
                  {teamSeasons.map((ts) => (
                    <option key={ts.id} value={ts.id} disabled={ts.id === teamAId}>
                      {ts.team_name} ({ts.team_acronym}) - {ts.season_name}
                    </option>
                  ))}
                </select>
              </div>

              {selectedTeamB && (
                <div className="p-3 rounded-lg bg-rose-950/20 border border-rose-500/20 flex items-center justify-between text-xs">
                  <span className="text-slate-300">Temporada:</span>
                  <span className="font-mono font-semibold text-rose-300">
                    {selectedTeamB.season_name}
                  </span>
                </div>
              )}
            </div>
          </div>

          {/* Configuration Controls: Format & Seed */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-4 border-t border-slate-800">
            {/* Format Selector */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">
                Formato da Série
              </label>
              <div className="grid grid-cols-3 gap-2">
                {(["BO1", "BO3", "BO5"] as MatchFormat[]).map((fmt) => (
                  <button
                    key={fmt}
                    type="button"
                    onClick={() => setMatchFormat(fmt)}
                    className={`py-2.5 rounded-lg text-xs font-mono font-bold transition-all border ${
                      matchFormat === fmt
                        ? "bg-amber-500/20 border-amber-500 text-amber-300 shadow-[0_0_12px_rgba(245,158,11,0.2)]"
                        : "bg-slate-950/60 border-slate-800 text-slate-400 hover:text-slate-200 hover:bg-slate-800"
                    }`}
                  >
                    {fmt}
                  </button>
                ))}
              </div>
              <p className="text-[11px] text-slate-500">
                {matchFormat === "BO1"
                  ? "Partida única direta sem revanche."
                  : matchFormat === "BO3"
                  ? "Melhor de 3 jogos (primeiro a vencer 2)."
                  : "Melhor de 5 jogos (primeiro a vencer 3)."}
              </p>
            </div>

            {/* Seed Input */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">
                  Seed Aleatória (Opcional)
                </label>
                <button
                  type="button"
                  onClick={() => setSeed(String(Math.floor(Math.random() * 1000000)))}
                  className="text-[11px] text-cyan-400 hover:text-cyan-300 font-mono underline"
                >
                  Gerar Aleatório
                </button>
              </div>
              <input
                type="number"
                placeholder="Ex: 42 (deixe vazio para aleatório)"
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 text-slate-100 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400 font-mono transition-colors"
              />
              <p className="text-[11px] text-slate-500">
                Fixar a seed permite reproduzir o mesmo resultado de simulação.
              </p>
            </div>
          </div>

          {/* Action: Simulate Button */}
          <div className="pt-4 border-t border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="text-xs text-slate-400">
              {!teamAId || !teamBId
                ? "Selecione ambas as equipes para iniciar a simulação."
                : teamAId === teamBId
                ? "As equipes selecionadas devem ser diferentes."
                : "Tudo pronto para a simulação!"}
            </div>

            <button
              onClick={handleSimulate}
              disabled={!teamAId || !teamBId || teamAId === teamBId || simulating}
              className={`px-8 py-3.5 rounded-xl font-bold text-sm tracking-wider uppercase transition-all shadow-lg flex items-center justify-center gap-2.5 ${
                !teamAId || !teamBId || teamAId === teamBId || simulating
                  ? "bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700"
                  : "bg-gradient-to-r from-amber-500 via-amber-400 to-amber-600 hover:from-amber-400 hover:to-amber-500 text-slate-950 border border-amber-400/50 hover:shadow-amber-500/25 cursor-pointer"
              }`}
            >
              {simulating ? (
                <>
                  <div className="w-4 h-4 border-2 border-slate-950 border-t-transparent rounded-full animate-spin" />
                  <span>Simulando Partida...</span>
                </>
              ) : (
                <>
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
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
                  <span>Simular Confronto</span>
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default function SimulationPage() {
  return (
    <Suspense
      fallback={
        <div className="container mx-auto max-w-5xl px-4 py-8 flex items-center justify-center min-h-[400px]">
          <div className="w-10 h-10 border-4 border-amber-500/30 border-t-amber-400 rounded-full animate-spin" />
        </div>
      }
    >
      <SimulationContent />
    </Suspense>
  );
}
