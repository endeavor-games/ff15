import type { TournamentMatch, TournamentStateData } from "@/lib/types";
import { displayRating } from "./tiers.ts";

export interface SideView {
  name: string;
  score: number;
  /** Nota e entrosamento, já em texto. */
  details: string;
}

export interface GameView {
  number: number;
  winner: string;
  minutes: number;
  /** Lado A, lado B. */
  kills: [number, number];
  acts: { title: string; text: string }[];
}

export interface MatchView {
  title: string;
  a: SideView;
  b: SideView;
  games: GameView[];
  /** Texto corrido, para quando não há detalhes de cada jogo. */
  log: string[];
}

const ACTS = { early: "Rotas", mid: "Objetivos", late: "Luta final" };

export function worldMatch(m: TournamentMatch, state: TournamentStateData, names: Record<number, string>): MatchView {
  const team = (id: number) => state.teams.find((t) => t.id === id);
  const user = state.teams.find((t) => t.is_user)?.id;
  const sides: [number, number][] = [
    [m.team_a_id, m.score_a],
    [m.team_b_id, m.score_b],
  ];
  if (m.team_b_id === user) sides.reverse();
  const [a, b] = sides.map(
    ([id, score]): SideView => ({
      name: names[id],
      score,
      details: `nota ${displayRating(team(id)?.overall)}, entrosamento ${displayRating(team(id)?.chemistry)}`,
    }),
  );
  const played = sides.some(([id]) => id === user);

  return {
    title: !played ? `${names[m.winner_id!]} venceu` : m.winner_id === user ? "Vitória" : "Derrota",
    a,
    b,
    games: (m.games_narrative ?? []).map((g) => {
      // A API diz o vencedor pela sigla, que não se repete num Mundial.
      const aWon = g.winner_name === team(sides[0][0])?.name;
      return {
        number: g.game_number,
        winner: aWon ? a.name : b.name,
        minutes: g.duration_min,
        kills: aWon ? [g.kills_winner, g.kills_loser] : [g.kills_loser, g.kills_winner],
        acts: g.acts.map((act) => ({ title: ACTS[act.phase], text: act.description })),
      };
    }),
    log: (m.narrative_log ?? []).map((line) => line.replace(/^[^\p{L}\p{N}]+/u, "")),
  };
}
