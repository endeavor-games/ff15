import type { GameNarrative, SimulatedMatch, TournamentMatch, TournamentStateData } from "@/lib/types";
import type { Dict } from "./i18n/pt.ts";
import { liveView, type LiveView } from "./live.ts";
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
  /** Nulo quando a partida não tem lances, como as jogadas antes deles existirem. */
  live: LiveView | null;
}

function gameView(g: GameNarrative, aWon: boolean, a: SideView, b: SideView, t: Dict): GameView {
  return {
    number: g.game_number,
    winner: aWon ? a.name : b.name,
    minutes: g.duration_min,
    kills: aWon ? [g.kills_winner, g.kills_loser] : [g.kills_loser, g.kills_winner],
    acts: g.acts.map((act) => ({ title: t.match[act.phase], text: act.description })),
  };
}

export function worldMatch(
  m: TournamentMatch,
  state: TournamentStateData,
  names: Record<number, string>,
  t: Dict,
): MatchView {
  const team = (id: number) => state.teams.find((x) => x.id === id);
  const user = state.teams.find((x) => x.is_user)?.id;
  const sides: [number, number][] = [
    [m.team_a_id, m.score_a],
    [m.team_b_id, m.score_b],
  ];
  if (m.team_b_id === user) sides.reverse();
  const [a, b] = sides.map(
    ([id, score]): SideView => ({
      name: names[id],
      score,
      details: t.match.teamDetails(displayRating(team(id)?.overall), displayRating(team(id)?.chemistry)),
    }),
  );
  const played = sides.some(([id]) => id === user);
  const games = m.games_narrative ?? [];
  // Quem ganha o último jogo ganhou a série: o nome gravado pode ser de uma versão antiga.
  const seriesWinner = games.at(-1)?.winner_name;
  const aWonSeries = m.winner_id === sides[0][0];

  return {
    title: !played ? t.match.won(names[m.winner_id!]) : m.winner_id === user ? t.match.victory : t.match.defeat,
    a,
    b,
    games: games.map((g) => gameView(g, (g.winner_name === seriesWinner) === aWonSeries, a, b, t)),
    log: (m.narrative_log ?? []).map((line) => line.replace(/^[^\p{L}\p{N}]+/u, "")),
    // Seu time é sempre o lado azul, mesmo quando o servidor o pôs como B.
    live: played ? liveView({ a: a.name, b: b.name }, m.rosters, games, m.team_b_id === user, true) : null,
  };
}

interface Team {
  id: number;
  name: string;
}

export function quickMatch(m: SimulatedMatch, teamA: Team, teamB: Team, t: Dict): MatchView {
  const side = (name: string, score: number, chemistry: number): SideView => ({
    name,
    score,
    details: t.match.chemistryEffect(
      chemistry.toLocaleString(t.locale, { style: "percent", maximumFractionDigits: 1, signDisplay: "exceptZero" }),
    ),
  });
  const a = side(teamA.name, m.wins_a, m.chemistry_modifier_a);
  const b = side(teamB.name, m.wins_b, m.chemistry_modifier_b);
  return {
    title: t.match.won(m.winner_team_season_id === teamA.id ? a.name : b.name),
    a,
    b,
    // Pelo id, e não pelo nome: o mesmo time pode jogar contra si em outro ano.
    games: m.games_narrative.map((g, i) => gameView(g, m.games[i].winner_team_season_id === teamA.id, a, b, t)),
    log: m.narrative_log,
    live: liveView({ a: a.name, b: b.name }, m.rosters, m.games_narrative, false, false),
  };
}
