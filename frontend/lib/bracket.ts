import type { PlayoffTie, TeamSeason, TournamentStateData, TournamentTeam } from "@/lib/types";
import type { Dict } from "./i18n/pt.ts";

type Names = Record<number, string>;

export interface TieSide {
  name: string;
  isUser: boolean;
  /** null enquanto o jogo não aconteceu. */
  score: number | null;
  won: boolean;
}

/** Lado null = confronto a definir. */
export interface Tie {
  id: string;
  a: TieSide | null;
  b: TieSide | null;
}

export interface Round {
  title: string;
  format: string;
  ties: Tie[];
}

/** "LCK 2024 Spring" vira "LCK 2024", a não ser que a liga tenha tido outro split no mesmo ano. */
export function seasonLabel(season: string, all: string[]): string {
  const year = season.match(/^.*?\d{4}/)?.[0] ?? season;
  return all.some((other) => other !== season && other.startsWith(year)) ? season : year;
}

export function teamLabel(ts: TeamSeason, all: TeamSeason[]): string {
  return `${ts.team_name}, ${seasonLabel(ts.season_name, all.map((t) => t.season_name))}`;
}

/** O Mundial envia só a sigla; nome e ano vêm da lista de times. */
export function worldTeamNames(teams: TournamentTeam[], all: TeamSeason[], t: Dict): Names {
  const seasons = new Map(all.map((ts) => [ts.id, ts]));
  return Object.fromEntries(
    teams.map((team) => {
      const ts = team.team_season_id == null ? undefined : seasons.get(team.team_season_id);
      const year = ts?.season_name.match(/\d{4}/)?.[0];
      return [team.id, team.is_user ? t.draft.yourTeam : ts ? (year ? `${ts.team_name}, ${year}` : ts.team_name) : team.name];
    }),
  );
}

// Dentro de cada fase, a ordem põe lado a lado os jogos que se encontram na fase seguinte.
function toRounds(
  slots: [string[], string[], string[]],
  find: (id: string) => Omit<Tie, "id"> | undefined,
  t: Dict,
): Round[] {
  const [quarters, semis, final] = slots.map((ids) => ids.map((id) => ({ id, ...(find(id) ?? { a: null, b: null }) })));
  return [
    { title: t.bracket.quarters, format: t.formats.BO3, ties: quarters },
    { title: t.bracket.semis, format: t.formats.BO3, ties: semis },
    { title: t.bracket.final, format: t.formats.BO5, ties: final },
  ];
}

export function worldRounds(state: TournamentStateData, names: Names, t: Dict): Round[] {
  const user = state.teams.find((team) => team.is_user)?.id;
  return toRounds([["QF1", "QF2", "QF3", "QF4"], ["SF1", "SF2"], ["FINAL"]], (id) => {
    const m = state.matches.find((x) => x.id === id);
    const side = (team: number, score: number): TieSide => ({
      name: names[team],
      isUser: team === user,
      score: m!.played ? score : null,
      won: m!.winner_id === team,
    });
    return m && { a: side(m.team_a_id, m.score_a), b: side(m.team_b_id, m.score_b) };
  }, t);
}

export function leagueRounds(ties: PlayoffTie[], names: Names, t: Dict): Round[] {
  return toRounds([["QF2", "QF1"], ["SF1", "SF2"], ["F"]], (id) => {
    const tie = ties.find((x) => x.slot === id);
    const side = (team: number, score?: number | null): TieSide => ({
      name: names[team],
      isUser: false,
      score: score ?? null,
      won: tie!.winner_id === team,
    });
    return tie && { a: side(tie.team_a_id, tie.games_a), b: side(tie.team_b_id, tie.games_b) };
  }, t);
}

export function playLabel(state: TournamentStateData, t: Dict): string | null {
  switch (state.phase) {
    case "GROUPS":
      return t.worlds.playRound(state.current_round);
    case "QUARTERS":
      return t.worlds.playQuarters;
    case "SEMIS":
      return t.worlds.playSemis;
    case "FINALS":
      return t.worlds.playFinal;
    default:
      return null;
  }
}

export function worldStatus(state: TournamentStateData, t: Dict): string {
  if (state.phase === "GROUPS") return t.worlds.groupStage(state.current_round);
  const phases: Record<string, string> = {
    QUARTERS: `${t.bracket.quarters}, ${t.formats.BO3}`,
    SEMIS: `${t.bracket.semis}, ${t.formats.BO3}`,
    FINALS: `${t.bracket.final}, ${t.formats.BO5}`,
  };
  const user = state.teams.find((team) => team.is_user)?.id;
  const out = state.matches.some(
    (m) =>
      m.phase !== "GROUPS" && m.played && m.winner_id !== user && (m.team_a_id === user || m.team_b_id === user),
  );
  return `${phases[state.phase] ?? ""}${out ? `. ${t.worlds.eliminated}` : ""}`;
}

// Códigos que a API manda em user_final_rank; nunca aparecem na tela.
const STOPPED: Record<string, "lostFinal" | "lostSemis" | "lostQuarters"> = {
  "VICE-CAMPEÃO": "lostFinal",
  SEMIFINALISTA: "lostSemis",
  "QUARTAS DE FINAL": "lostQuarters",
};

export function worldOutcome(state: TournamentStateData, names: Names, t: Dict): string | null {
  if (state.phase !== "COMPLETED" || state.champion_id == null) return null;
  if (state.teams.find((team) => team.id === state.champion_id)?.is_user) return t.worlds.youAreChampion;
  const stopped = STOPPED[state.user_final_rank ?? ""];
  return `${t.worlds.championIs(names[state.champion_id])}${stopped ? ` ${t.worlds[stopped]}` : ""}`;
}
