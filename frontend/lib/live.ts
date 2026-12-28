/**
 * A partida ao vivo sem desenho: os lances que o servidor mandou viram um roteiro
 * em segundos de tela, e o placar de qualquer instante sai só desse roteiro.
 * Por isso pular para o fim e assistir até o fim dão sempre o mesmo placar.
 */
import type { Dict } from "./i18n/pt.ts";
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
  /** Menor folga entre dois lances, quando o jogo tem lances demais para 40 segundos. */
  minGap: 0.35,
  /** Estruturas que caem em sequência no mesmo avanço. */
  chainGap: 0.2,
  chainMinutes: 1.5,
  /** Jogos salvos antes dos inibidores: só o último avanço encadeava. */
  legacyChainMinutes: 0.3,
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
  /** Duas lutas a menos que isso, em minutos de jogo, podem virar uma só. */
  mergeMinutes: 2,
};

const STRUCTURES = new Set(["tower", "inhibitor"]);
const OBJECTIVES = new Set(["dragon", "baron", "herald", "elder"]);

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

function layout(game: LiveGame, gap: number): Beat[] {
  const beats: Beat[] = [];
  const chainMinutes = game.events.some((e) => e.kind === "inhibitor") ? T.chainMinutes : T.legacyChainMinutes;
  let cursor = T.opening;
  game.events.forEach((event, i) => {
    const prev = game.events[i - 1];
    // O mesmo avanço: estruturas do mesmo time na mesma rota, ou as do Nexus logo depois.
    const chained =
      STRUCTURES.has(event.kind) &&
      STRUCTURES.has(prev?.kind) &&
      prev.side === event.side &&
      (prev.place === event.place || event.place === "base") &&
      event.minute - prev.minute < chainMinutes;
    // A viagem cabe no respiro entre dois lances; a um objetivo, mais longa, o alonga.
    const reach = Math.min(T.travel, gap);
    const travel = chained ? 0 : OBJECTIVES.has(event.kind) ? reach + T.objectiveTravel - T.travel : reach;
    const start = chained ? beats.at(-1)!.end + T.chainGap : cursor + travel - reach;
    const n = event.kills.length;
    const length =
      {
        fight: T.fight + (aces(event) ? T.ace : 0),
        baron: T.fight + T.baron,
        dragon: T.dragon,
        herald: T.dragon,
        elder: T.dragon,
        tower: T.tower,
        inhibitor: T.tower,
        nexus: T.nexus,
      }[event.kind] +
      n * T.perKill;
    const killTimes = event.kills.map((_, j) => start + T.firstKill + j * T.perKill);
    const at = OBJECTIVES.has(event.kind)
      ? event.kind === "baron"
        ? start + length - 0.1
        : start + T.dragonFalls
      : STRUCTURES.has(event.kind)
        ? start + T.towerFalls
        : event.kind === "nexus"
          ? start + T.nexusFalls
          : (killTimes.at(-1) ?? start);
    beats.push({ event, travel, start, end: start + length, killTimes, at });
    cursor = start + length + gap;
  });
  return beats;
}

const length = (beats: Beat[]) => beats.at(-1)!.end + T.tail;

/** Junta duas lutas seguidas se ninguém que morreu na primeira age na segunda. */
function mergeable(a: TimelineEvent, b: TimelineEvent): boolean {
  if (a.kind !== "fight" || b.kind !== "fight" || b.minute - a.minute >= T.mergeMinutes) return false;
  const dead = new Set(a.kills.map((k) => `${other(k.side)}-${k.victim}`));
  return !b.kills.some((k) =>
    [`${k.side}-${k.killer}`, `${other(k.side)}-${k.victim}`, ...k.assists.map((r) => `${k.side}-${r}`)].some((p) => dead.has(p)),
  );
}

function fit(game: LiveGame): Beat[] {
  let beats = layout(game, T.gap);
  if (length(beats) <= T.longest) return beats;
  // Lances demais: primeiro encurta a folga entre eles, sem encurtar nenhum lance.
  const tight = (g: LiveGame) => {
    const natural = length(layout(g, T.gap));
    const gap = Math.max(T.minGap, T.gap - ((natural - T.longest) * T.gap) / (natural - length(layout(g, 0))));
    return layout(g, gap);
  };
  beats = tight(game);
  let events = game.events;
  // Ainda não cabe: as lutas mais próximas viram uma só, até caber. Só então a escala encolhe os lances.
  while (length(beats) > T.longest) {
    const pairs = events.map((e, i) => i).filter((i) => i > 0 && mergeable(events[i - 1], events[i]));
    if (!pairs.length) break;
    const i = pairs.reduce((best, j) => (events[j].minute - events[j - 1].minute < events[best].minute - events[best - 1].minute ? j : best));
    const [a, b] = [events[i - 1], events[i]];
    const kills = [...a.kills, ...b.kills];
    const side = kills.filter((k) => k.side === "a").length >= kills.length / 2 ? "a" : "b";
    events = [...events.slice(0, i - 1), { ...b, minute: a.minute, place: a.place, side, kills }, ...events.slice(i + 1)];
    beats = tight({ ...game, events });
  }
  return beats;
}

export function buildScript(game: LiveGame): Script {
  const beats = fit(game);
  const natural = length(beats);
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

export function minuteAt(script: Script, t: number): number {
  let [t0, m0] = [0, 0];
  for (const b of script.beats) {
    if (t < b.start) return m0 + ((b.event.minute - m0) * (t - t0)) / (b.start - t0);
    [t0, m0] = [b.start, b.event.minute];
  }
  return m0;
}

const handle = (live: LiveView, side: SideId, role: Role) =>
  live.lineups[side].find((p) => p.role === role)?.handle ?? role;

export function eventLines(beat: Beat, live: LiveView, t: Dict): LogLine[] {
  const { event: e } = beat;
  const name = live.names[e.side];
  const line = (time: number, side: SideId, text: string): LogLine => ({ time, minute: e.minute, side, text });
  const kills = e.kills.map((k, j) =>
    line(beat.killTimes[j], k.side, t.live.kill(handle(live, k.side, k.killer), handle(live, other(k.side), k.victim))),
  );
  const lane = { top: t.live.topInhibitor, mid: t.live.midInhibitor, bot: t.live.botInhibitor };
  const objective = {
    fight: null,
    dragon: t.live.dragon,
    herald: t.live.herald,
    elder: t.live.elder,
    baron: e.stolen ? t.live.steal : t.live.baron,
    tower: e.place === "base" ? t.live.nexusTower : t.live.tower,
    inhibitor: lane[e.place as keyof typeof lane],
    nexus: t.live.nexus,
  }[e.kind];
  return objective ? [...kills, line(beat.at, e.side, objective(name))] : kills;
}

const zero = () => ({ a: 0, b: 0 });
const stats = () =>
  Object.fromEntries(ROLES.map((r) => [r, { k: 0, d: 0, a: 0 }])) as Score["players"]["a"];

/** Placar em `time` segundos, calculado do zero a cada chamada. */
export function scoreAt(script: Script, time: number, ...words: [live: LiveView, t: Dict] | []): Score {
  const [live, t] = words;
  const score: Score = {
    minute: minuteAt(script, time),
    gold: 0,
    kills: zero(),
    towers: zero(),
    dragons: zero(),
    players: { a: stats(), b: stats() },
    log: [],
  };
  for (const beat of script.beats) {
    if (beat.start > time) break;
    const e = beat.event;
    e.kills.forEach((k, j) => {
      if (beat.killTimes[j] > time) return;
      score.kills[k.side]++;
      score.players[k.side][k.killer].k++;
      score.players[other(k.side)][k.victim].d++;
      k.assists.forEach((r) => score.players[k.side][r].a++);
    });
    if (beat.at <= time) {
      if (e.kind === "tower") score.towers[e.side]++;
      if (e.kind === "dragon") score.dragons[e.side]++;
      score.gold = e.gold;
    }
    score.log.push(...(live && t ? eventLines(beat, live, t) : placeholderLines(beat)).filter((l) => l.time <= time));
  }
  return score;
}

/** Sem nomes, só para contar: uma linha por abate e por objetivo. */
function placeholderLines(beat: Beat): LogLine[] {
  const { event: e } = beat;
  const lines = e.kills.map((k, j) => ({ time: beat.killTimes[j], minute: e.minute, side: k.side, text: "" }));
  return e.kind === "fight" ? lines : [...lines, { time: beat.at, minute: e.minute, side: e.side, text: "" }];
}
