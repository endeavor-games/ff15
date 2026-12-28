"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { leagueRounds, seasonLabel } from "@/lib/bracket";
import type { LeagueBracketResponse, LeagueStandingsResponse, Season, TeamSeason } from "@/lib/types";
import { Bracket } from "@/components/Bracket";
import { Button } from "@/components/Button";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { GroupTable } from "@/components/GroupTable";
import { Notice } from "@/components/Notice";
import { Tabs } from "@/components/Tabs";

interface League {
  standings: LeagueStandingsResponse;
  bracket: LeagueBracketResponse;
}

const seasonName = (s: Season) => `${s.league} ${s.year} ${s.split_name}`;

/** null = temporada ainda não simulada. */
async function getLeague(seasonId: number): Promise<League | null> {
  try {
    const [standings, bracket] = await Promise.all([api.getLeagueStandings(seasonId), api.getLeagueBracket(seasonId)]);
    return { standings, bracket };
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) return null;
    throw err;
  }
}

export default function LeaguesPage() {
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [names, setNames] = useState<Record<number, string>>({});
  const [seasonId, setSeasonId] = useState<number | null>(null);
  /** undefined = carregando. */
  const [league, setLeague] = useState<League | null | undefined>(undefined);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [tab, setTab] = useState("standings");
  const [busy, setBusy] = useState(false);
  // O estado só muda no próximo desenho; a ref barra o segundo clique já neste.
  const simulating = useRef(false);
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [adminToken, setAdminToken] = useState<string | null>(null);

  useEffect(() => setAdminToken(localStorage.getItem("ff15_admin_token")), []);

  const loadSeasons = useCallback(async () => {
    setFailed(false);
    try {
      const [allSeasons, teams]: [Season[], TeamSeason[]] = await Promise.all([
        api.listSeasons(),
        api.listTeamSeasons(),
      ]);
      setSeasons(allSeasons);
      setNames(Object.fromEntries(teams.map((ts) => [ts.id, ts.team_name])));
      setSeasonId(allSeasons[0]?.id ?? null);
    } catch {
      setFailed(true);
    }
  }, []);

  useEffect(() => {
    loadSeasons();
  }, [loadSeasons]);

  useEffect(() => {
    if (seasonId === null) return;
    // Resposta de uma temporada que já saiu da tela é descartada.
    let current = true;
    setLeague(undefined);
    setFailed(false);
    setError(null);
    getLeague(seasonId).then(
      (loaded) => current && setLeague(loaded),
      () => current && setFailed(true),
    );
    return () => {
      current = false;
    };
  }, [seasonId, attempt]);

  // O seletor fica travado enquanto simula, então a temporada não muda no meio.
  async function simulate(token?: string | null) {
    if (seasonId === null || simulating.current) return;
    simulating.current = true;
    setBusy(true);
    setError(null);
    try {
      await api.simulateLeague(seasonId, null, token);
      setLeague(await getLeague(seasonId));
    } catch (err) {
      const status = err instanceof ApiError ? err.status : null;
      if (status === 409) setAttempt((n) => n + 1); // Alguém simulou antes: mostra o resultado que já existe.
      else if (status === 401) setError("Sua chave de administrador não vale mais. Entre de novo em Admin.");
      else if (status === 422) setError("Faltam jogadores com nota para simular esta temporada.");
      else setError("Não foi possível simular a temporada. Tente de novo.");
    } finally {
      simulating.current = false;
      setBusy(false);
    }
  }

  const rounds = useMemo(() => (league ? leagueRounds(league.bracket.ties, names) : []), [league, names]);
  const allNames = seasons.map(seasonName);

  return (
    <div className="landscape flex-1">
      <div className="mx-auto w-full max-w-[1280px] px-[18px] pb-10 pt-[22px] md:px-12">
        {error && <Notice message={error} onClose={() => setError(null)} />}
        <h1 className="text-[28px] font-bold leading-tight text-lol-gold-100 md:text-4xl">Ligas</h1>

        {seasons.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-x-7 gap-y-2">
            <label className="flex items-center gap-3 text-[17px]">
              Temporada
              <select
                value={seasonId ?? ""}
                onChange={(e) => setSeasonId(Number(e.target.value))}
                disabled={busy}
                className="border border-lol-gold-500 bg-lol-bg px-3.5 py-2.5 text-lol-gold-100 [color-scheme:dark] disabled:text-[#8f8b7c]"
              >
                {seasons.map((s) => (
                  <option key={s.id} value={s.id}>
                    {seasonLabel(seasonName(s), allNames)}
                  </option>
                ))}
              </select>
            </label>
            {/* Refazer apaga o resultado que todo mundo vê: só para administradores. */}
            {league && adminToken && (
              <button
                type="button"
                className="text-link"
                aria-disabled={busy || undefined}
                onClick={() => !busy && setConfirming(true)}
              >
                {busy ? "Simulando…" : "Simular de novo"}
              </button>
            )}
          </div>
        )}

        <div className="mt-8">
          {failed ? (
            <Notice
              message="Não foi possível carregar as ligas. Confira sua conexão."
              onRetry={seasonId === null ? loadSeasons : () => setAttempt((n) => n + 1)}
            />
          ) : league === undefined ? (
            <Skeleton />
          ) : league === null ? (
            <>
              <h2 className="text-xl font-bold text-lol-gold-100">Esta temporada ainda não foi simulada</h2>
              <p className="mb-6 mt-2 text-[17px]">
                São dois grupos, com séries MD3. Os três primeiros de cada um vão para o mata-mata.
              </p>
              <Button onClick={() => simulate()} busy={busy} busyLabel="Simulando…">
                Simular temporada
              </Button>
            </>
          ) : (
            <Tabs
              label="Fases da liga"
              tabs={[
                { id: "standings", label: "Classificação" },
                { id: "playoffs", label: "Mata-mata" },
              ]}
              value={tab}
              onChange={setTab}
            >
              <div className="pt-6">
                {tab === "playoffs" ? (
                  <Bracket rounds={rounds} />
                ) : (
                  <Standings standings={league.standings} names={names} />
                )}
              </div>
            </Tabs>
          )}
        </div>
      </div>
      <ConfirmDialog
        open={confirming}
        title="Simular de novo"
        text="Isso apaga o resultado atual desta temporada."
        confirmLabel="Simular de novo"
        onCancel={() => setConfirming(false)}
        onConfirm={() => {
          setConfirming(false);
          simulate(adminToken);
        }}
      />
    </div>
  );
}

function Standings({ standings, names }: { standings: LeagueStandingsResponse; names: Record<number, string> }) {
  return (
    <>
      <div className="grid gap-x-14 gap-y-8 lg:grid-cols-2">
        {Object.entries(standings.groups).map(([group, rows]) => (
          <GroupTable
            key={group}
            title={`Grupo ${group}`}
            rows={rows.map((r) => ({
              id: r.team_season_id,
              name: names[r.team_season_id],
              wins: r.wins,
              losses: r.losses,
              diff: r.games_won - r.games_lost,
            }))}
          />
        ))}
      </div>
      <p className="mt-4">
        O primeiro de cada grupo vai direto para a semifinal. O segundo e o terceiro jogam as quartas.
      </p>

      <h2 className="mt-12 text-xl font-bold text-lol-gold-100">Colocação final</h2>
      <ol className="mt-2 max-w-[560px] text-[17px]">
        {standings.final_standings.map(({ team_season_id, standing }) => (
          <li
            key={team_season_id}
            className={`flex gap-3 border-t border-lol-gold-500/40 px-3 py-2.5 ${
              standing === 1 ? "font-semibold text-lol-gold-100" : ""
            }`}
          >
            <span className="w-7 tabular-nums">{standing}</span>
            <span>
              {names[team_season_id]}
              {standing === 1 && ", campeão"}
            </span>
          </li>
        ))}
      </ol>
    </>
  );
}

function Skeleton() {
  return (
    <div aria-busy="true">
      <p role="status" className="sr-only">
        Carregando
      </p>
      <div className="h-11 max-w-[320px] bg-[#0e1a2d]" />
      <div className="mt-8 grid gap-x-14 gap-y-8 lg:grid-cols-2">
        <div className="h-64 bg-[#0e1a2d]" />
        <div className="h-64 bg-[#0e1a2d]" />
      </div>
    </div>
  );
}
