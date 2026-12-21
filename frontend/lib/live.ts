/**
 * A partida ao vivo sem desenho: os lances que o servidor mandou viram um roteiro
 * em segundos de tela, e o placar de qualquer instante sai só desse roteiro.
 * Por isso pular para o fim e assistir até o fim dão sempre o mesmo placar.
 */
import type { GameNarrative, LineupPlayer, Lineups, Role, TimelineEvent } from "@/lib/types";

export type SideId = "a" | "b";

export interface LiveGame {
  number: number;
  winner: SideId;
  events: TimelineEvent[];
}

export interface LiveView {
  /** "a" é sempre o lado azul. */
  names: Record<SideId, string>;
  lineups: Record<SideId, LineupPlayer[]>;
  games: LiveGame[];
  /** Falso na Partida rápida, que não tem "seu time". */
  userIsA: boolean;
}

export interface Beat {
  event: TimelineEvent;
  /** Segundos antes de `start` em que os jogadores começam a ir ao lugar. */
  travel: number;
  start: number;
  end: number;
  /** Momento de cada abate, na ordem de `event.kills`. */
  killTimes: number[];
  /** Momento em que o objetivo cai; nas lutas, o último abate. */
  at: number;
}

export interface Script {
  beats: Beat[];
  duration: number;
}

export interface LogLine {
  time: number;
  minute: number;
  side: SideId;
  text: string;
}

export interface Score {
  minute: number;
  gold: number;
  kills: Record<SideId, number>;
  towers: Record<SideId, number>;
  dragons: Record<SideId, number>;
  players: Record<SideId, Record<Role, { k: number; d: number; a: number }>>;
  /** Do mais antigo ao mais novo. */
  log: LogLine[];
}

export const ROLES: Role[] = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];
export const other = (side: SideId): SideId => (side === "a" ? "b" : "a");

/** Tempos de tela, em segundos, medidos no protótipo. */
const T = {
  opening: 2,
  travel: 0.85,
  objectiveTravel: 1.5,
  gap: 0.95,
  /** Torres que caem em sequência na mesma rota. */
  chainGap: 0.2,
  chainMinutes: 0.3,
  tail: 0.4,
  firstKill: 0.35,
  perKill: 0.42,
  fight: 0.55,
  ace: 0.5,
  baron: 0.5,
  dragon: 1.1,
  dragonFalls: 0.6,
  tower: 0.7,
  towerFalls: 0.45,
  nexus: 2,
  nexusFalls: 0.7,
  shortest: 25,
  longest: 40,
};

function flip(e: TimelineEvent): TimelineEvent {
  return {
    ...e,
    side: other(e.side),
    gold: -e.gold,
    kills: e.kills.map((k) => ({ ...k, side: other(k.side) })),
  };
}

export function liveView(
  names: Record<SideId, string>,
  rosters: Lineups | null | undefined,
  games: GameNarrative[],
  swap: boolean,
  userIsA: boolean,
): LiveView | null {
  if (!rosters || rosters.a?.length !== 5 || rosters.b?.length !== 5) return null;
  if (!games.length || games.some((g) => !g.timeline?.length)) return null;
  return {
    names,
    lineups: swap ? { a: rosters.b, b: rosters.a } : { a: rosters.a, b: rosters.b },
    userIsA,
    games: games.map((g) => {
      const events = swap ? g.timeline!.map(flip) : g.timeline!;
      return { number: g.game_number, winner: events.at(-1)!.side, events };
    }),
  };
}

const aces = (e: TimelineEvent) =>
  (["a", "b"] as const).some((s) => e.kills.filter((k) => k.side === s).length >= 5);

export function buildScript(game: LiveGame): Script {
  const beats: Beat[] = [];
  let cursor = T.opening;
  game.events.forEach((event, i) => {
    const prev = game.events[i - 1];
    const chained =
      event.kind === "tower" &&
      prev?.kind === "tower" &&
      prev.side === event.side &&
      prev.place === event.place &&
      event.minute - prev.minute < T.chainMinutes;
    const objective = event.kind === "dragon" || event.kind === "baron";
    const travel = chained ? 0 : objective ? T.objectiveTravel : T.travel;
    // Entre dois lances há um respiro; a viagem a um objetivo, mais longa, o alonga.
    const start = chained ? beats.at(-1)!.end + T.chainGap : cursor + Math.max(0, travel - T.travel);
    const n = event.kills.length;
    const length = {
      fight: T.fight + n * T.perKill + (aces(event) ? T.ace : 0),
      baron: T.fight + n * T.perKill + T.baron,
      dragon: T.dragon,
      tower: T.tower,
      nexus: T.nexus,
    }[event.kind];
    const killTimes = event.kills.map((_, j) => start + T.firstKill + j * T.perKill);
    const at =
      event.kind === "dragon"
        ? start + T.dragonFalls
        : event.kind === "tower"
          ? start + T.towerFalls
          : event.kind === "nexus"
            ? start + T.nexusFalls
            : event.kind === "baron"
              ? start + length - 0.1
              : (killTimes.at(-1) ?? start);
    beats.push({ event, travel, start, end: start + length, killTimes, at });
    cursor = start + length + T.gap;
  });
  const natural = beats.at(-1)!.end + T.tail;
  // Jogo curto demais ou longo demais é esticado ou encolhido por inteiro.
  const k = Math.min(T.longest, Math.max(T.shortest, natural)) / natural;
  const scale = (x: number) => x * k;
  return {
    duration: natural * k,
    beats: beats.map((b) => ({
      ...b,
      travel: scale(b.travel),
      start: scale(b.start),
      end: scale(b.end),
      at: scale(b.at),
      killTimes: b.killTimes.map(scale),
    })),
  };
}

function minuteAt(script: Script, t: number): number {
  let [t0, m0] = [0, 0];
  for (const b of script.beats) {
    if (t < b.start) return m0 + ((b.event.minute - m0) * (t - t0)) / (b.start - t0);
    [t0, m0] = [b.start, b.event.minute];
  }
  return m0;
}

const handle = (live: LiveView, side: SideId, role: Role) =>
  live.lineups[side].find((p) => p.role === role)?.handle ?? role;

export function eventLines(beat: Beat, live: LiveView): LogLine[] {
  const { event: e } = beat;
  const name = live.names[e.side];
  const line = (time: number, side: SideId, text: string): LogLine => ({ time, minute: e.minute, side, text });
  const kills = e.kills.map((k, j) =>
    line(beat.killTimes[j], k.side, `${handle(live, k.side, k.killer)} eliminou ${handle(live, other(k.side), k.victim)}`),
  );
  const objective = {
    fight: null,
    dragon: `${name} abateu o dragão`,
    baron: `${name} ${e.stolen ? "roubou" : "levou"} o Barão`,
    tower: `${name} derrubou uma torre`,
    nexus: `${name} destruiu o Nexus`,
  }[e.kind];
  return objective ? [...kills, line(beat.at, e.side, objective)] : kills;
}

const zero = () => ({ a: 0, b: 0 });
const stats = () =>
  Object.fromEntries(ROLES.map((r) => [r, { k: 0, d: 0, a: 0 }])) as Score["players"]["a"];

/** Placar em `t` segundos, calculado do zero a cada chamada. */
export function scoreAt(script: Script, t: number, live?: LiveView): Score {
  const score: Score = {
    minute: minuteAt(script, t),
    gold: 0,
    kills: zero(),
    towers: zero(),
    dragons: zero(),
    players: { a: stats(), b: stats() },
    log: [],
  };
  for (const beat of script.beats) {
    if (beat.start > t) break;
    const e = beat.event;
    e.kills.forEach((k, j) => {
      if (beat.killTimes[j] > t) return;
      score.kills[k.side]++;
      score.players[k.side][k.killer].k++;
      score.players[other(k.side)][k.victim].d++;
      k.assists.forEach((r) => score.players[k.side][r].a++);
    });
    if (beat.at <= t) {
      if (e.kind === "tower") score.towers[e.side]++;
      if (e.kind === "dragon") score.dragons[e.side]++;
      score.gold = e.gold;
    }
    score.log.push(...(live ? eventLines(beat, live) : placeholderLines(beat)).filter((l) => l.time <= t));
  }
  return score;
}

/** Sem nomes, só para contar: uma linha por abate e por objetivo. */
function placeholderLines(beat: Beat): LogLine[] {
  const { event: e } = beat;
  const lines = e.kills.map((k, j) => ({ time: beat.killTimes[j], minute: e.minute, side: k.side, text: "" }));
  return e.kind === "fight" ? lines : [...lines, { time: beat.at, minute: e.minute, side: e.side, text: "" }];
}
