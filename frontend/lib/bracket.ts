import type { PlayoffTie, TeamSeason, TournamentStateData, TournamentTeam } from "@/lib/types";

type Names = Record<number, string>;

export interface TieSide {
  name: string;
  isUser: boolean;
  /** null enquanto o jogo não aconteceu. */
  score: number | null;
  won: boolean;
}

/** Lado null = "A definir". */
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
export function worldTeamNames(teams: TournamentTeam[], all: TeamSeason[]): Names {
  const seasons = new Map(all.map((ts) => [ts.id, ts]));
  return Object.fromEntries(
    teams.map((t) => {
      const ts = t.team_season_id == null ? undefined : seasons.get(t.team_season_id);
      const year = ts?.season_name.match(/\d{4}/)?.[0];
      return [t.id, t.is_user ? "Seu time" : ts ? (year ? `${ts.team_name}, ${year}` : ts.team_name) : t.name];
    }),
  );
}

// Dentro de cada fase, a ordem põe lado a lado os jogos que se encontram na fase seguinte.
function toRounds(slots: [string[], string[], string[]], find: (id: string) => Omit<Tie, "id"> | undefined): Round[] {
  const [quarters, semis, final] = slots.map((ids) => ids.map((id) => ({ id, ...(find(id) ?? { a: null, b: null }) })));
  return [
    { title: "Quartas", format: "MD3", ties: quarters },
    { title: "Semifinais", format: "MD3", ties: semis },
    { title: "Final", format: "MD5", ties: final },
  ];
}

export function worldRounds(state: TournamentStateData, names: Names): Round[] {
  const user = state.teams.find((t) => t.is_user)?.id;
  return toRounds([["QF1", "QF2", "QF3", "QF4"], ["SF1", "SF2"], ["FINAL"]], (id) => {
    const m = state.matches.find((x) => x.id === id);
    const side = (team: number, score: number): TieSide => ({
      name: names[team],
      isUser: team === user,
      score: m!.played ? score : null,
      won: m!.winner_id === team,
    });
    return m && { a: side(m.team_a_id, m.score_a), b: side(m.team_b_id, m.score_b) };
  });
}

export function leagueRounds(ties: PlayoffTie[], names: Names): Round[] {
  return toRounds([["QF2", "QF1"], ["SF1", "SF2"], ["F"]], (id) => {
    const t = ties.find((x) => x.slot === id);
    const side = (team: number, score?: number | null): TieSide => ({
      name: names[team],
      isUser: false,
      score: score ?? null,
      won: t!.winner_id === team,
    });
    return t && { a: side(t.team_a_id, t.games_a), b: side(t.team_b_id, t.games_b) };
  });
}

export function playLabel(state: TournamentStateData): string | null {
  switch (state.phase) {
    case "GROUPS":
      return `Jogar rodada ${state.current_round}`;
    case "QUARTERS":
      return "Jogar quartas";
    case "SEMIS":
      return "Jogar semifinal";
    case "FINALS":
      return "Jogar final";
    default:
      return null;
  }
}

const PHASES: Record<string, string> = { QUARTERS: "Quartas, MD3", SEMIS: "Semifinais, MD3", FINALS: "Final, MD5" };

export function worldStatus(state: TournamentStateData): string {
  if (state.phase === "GROUPS") return `Fase de grupos, rodada ${state.current_round} de 3`;
  const user = state.teams.find((t) => t.is_user)?.id;
  const out = state.matches.some(
    (m) =>
      m.phase !== "GROUPS" && m.played && m.winner_id !== user && (m.team_a_id === user || m.team_b_id === user),
  );
  return `${PHASES[state.phase] ?? ""}${out ? ". Seu time foi eliminado." : ""}`;
}

const STOPPED: Record<string, string> = {
  "VICE-CAMPEÃO": " Você perdeu a final.",
  SEMIFINALISTA: " Você parou na semifinal.",
  "QUARTAS DE FINAL": " Você parou nas quartas.",
};

export function worldOutcome(state: TournamentStateData, names: Names): string | null {
  if (state.phase !== "COMPLETED" || state.champion_id == null) return null;
  if (state.teams.find((t) => t.id === state.champion_id)?.is_user) return "Você é campeão mundial";
  return `${names[state.champion_id]} é campeão.${STOPPED[state.user_final_rank ?? ""] ?? ""}`;
}
