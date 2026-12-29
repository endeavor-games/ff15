/**
 * O movimento da partida ao vivo, sem DOM: onde cada jogador está, quem está
 * morto, a câmera e os efeitos. Posições e mortes saem só do roteiro e do tempo;
 * só as fagulhas usam sorte, porque não contam nada.
 */
import type { Role } from "@/lib/types";
import {
  BARON, BASE, DRAGON, HOME, INHIBITORS, JUNGLE_ROUTE, NEXUS, NEXUS_TOWERS, PLACES, RIVER, TOWERS, type Point,
} from "./arena.ts";
import { ROLES, minuteAt, other, type Beat, type Script, type SideId } from "./live.ts";

export interface ScenePlayer {
  side: SideId;
  role: Role;
  x: number;
  y: number;
  dead: boolean;
  /** Está no lance atual. */
  fighting: boolean;
  /** Último golpe recebido, em segundos de tela; 0 se nunca. */
  hitAt: number;
}

export type AnnouncementKind = "firstKill" | "dragon" | "baron" | "ace" | "nexus";

export interface Announcement {
  time: number;
  kind: AnnouncementKind;
  side: SideId;
  beat: Beat;
}

export interface Bolt { from: ScenePlayer; to: ScenePlayer; side: SideId; life: number; width: number }
export interface Ring { x: number; y: number; color: string; radius: number; age: number }
export interface Spark { x: number; y: number; vx: number; vy: number; life: number; color: string }

export interface Scene {
  script: Script;
  effects: boolean;
  t: number;
  players: ScenePlayer[];
  camera: { x: number; y: number; zoom: number };
  /** Torres derrubadas, como "a-mid-0": lado dono, rota (ou "base", as do Nexus) e ordem. */
  fallen: Set<string>;
  /** Inibidores caídos agora, como "a-mid"; voltam 5 minutos de jogo depois. */
  inhibitors: Set<string>;
  pit: "dragon" | "baron" | null;
  bolts: Bolt[];
  rings: Ring[];
  sparks: Spark[];
  announcements: Announcement[];
  announcement: Announcement | null;
  /** Clarão do Nexus, de 1 a 0. */
  flash: number;
  /** Vantagem de ouro suavizada, para a barra e as tropas. */
  gold: number;
}

const COLOR: Record<SideId, string> = { a: "#3fc1e0", b: "#e8574f" };
const BARON_COLOR = "#b06cf0";
const DRAGON_COLOR = "#f0a24a";
const ANNOUNCE_FOR = 1.75;
const RESPAWN = 2.6;
/** Um golpe por segundo a cada 0,34 s, no máximo: três clarões por segundo. */
const HIT_EVERY = 0.34;
const STEP = 0.05;

type Lane = "top" | "mid" | "bot";

const sign = (side: SideId) => (side === "a" ? 1 : -1);
const key = (side: SideId, role: Role) => `${side}-${role}`;
const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

/** Quem está por perto de cada tipo de lance, além de quem abate, morre ou ajuda. */
const NEARBY: Record<string, Role[]> = {
  top: ["TOP", "JUNGLE"],
  mid: ["MID", "JUNGLE"],
  bot: ["ADC", "SUPPORT", "JUNGLE"],
  river: ["JUNGLE", "MID", "SUPPORT"],
  base: ROLES,
  dragon: ["JUNGLE", "MID", "SUPPORT"],
  baron: ROLES,
  herald: ["JUNGLE", "TOP", "MID"],
  elder: ROLES,
};

/** Objetivos de poço: quem vai, por onde e onde cai. */
const PIT: Partial<Record<string, "dragon" | "baron">> = { dragon: "dragon", elder: "dragon", baron: "baron", herald: "baron" };
const STRUCTURE = new Set(["tower", "inhibitor"]);
/** Um inibidor volta depois disto, em minutos de jogo. */
const INHIBITOR_BACK = 5;

function participants(beat: Beat): Record<SideId, Set<Role>> {
  const e = beat.event;
  const late = e.minute >= 20 && e.kind === "fight";
  const nearby = late ? ROLES : e.kind === "fight" ? NEARBY[e.place] : NEARBY[e.kind] ?? [];
  const out = { a: new Set<Role>(), b: new Set<Role>() };
  if (STRUCTURE.has(e.kind)) ["MID", "ADC", "SUPPORT"].forEach((r) => out[e.side].add(r as Role));
  if (e.kind === "fight" || PIT[e.kind])
    for (const side of ["a", "b"] as const) nearby.forEach((r) => out[side].add(r));
  for (const k of e.kills) {
    out[k.side].add(k.killer);
    out[other(k.side)].add(k.victim);
    k.assists.forEach((r) => out[k.side].add(r));
  }
  return out;
}

/** Intervalos [morre, volta] de cada jogador, calculados uma vez do roteiro. */
function deaths(script: Script): Map<string, [number, number][]> {
  const acts = new Map<string, number[]>();
  script.beats.forEach((beat) => {
    const who = participants(beat);
    for (const side of ["a", "b"] as const)
      who[side].forEach((r) => acts.set(key(side, r), [...(acts.get(key(side, r)) ?? []), beat.start - beat.travel]));
  });
  const loser = other(script.beats.at(-1)!.event.side);
  const lastFight = script.beats.findLastIndex((b) => b.event.kills.length > 0);
  const out = new Map<string, [number, number][]>();
  script.beats.forEach((beat, i) =>
    beat.event.kills.forEach((k, j) => {
      const id = key(other(k.side), k.victim);
      const die = beat.killTimes[j];
      const nextAct = (acts.get(id) ?? []).find((t) => t > die) ?? Infinity;
      // Quem perde a luta final não volta: o Nexus cai antes.
      const back = i === lastFight && other(k.side) === loser ? Infinity : Math.min(die + RESPAWN, nextAct);
      out.set(id, [...(out.get(id) ?? []), [die, back]]);
    }),
  );
  return out;
}

const ANNOUNCED: Partial<Record<string, AnnouncementKind>> = { baron: "baron", nexus: "nexus" };

function announcements(script: Script): Announcement[] {
  const out: Announcement[] = [];
  const dragons = new Set<SideId>();
  for (const beat of script.beats) {
    const e = beat.event;
    if (!out.some((a) => a.kind === "firstKill") && beat.killTimes.length)
      out.push({ time: beat.killTimes[0], kind: "firstKill", side: e.kills[0].side, beat });
    if (e.kind === "dragon" && !dragons.has(e.side)) {
      dragons.add(e.side);
      out.push({ time: beat.at, kind: "dragon", side: e.side, beat });
    }
    const kind = ANNOUNCED[e.kind];
    if (kind) out.push({ time: beat.at, kind, side: e.side, beat });
    for (const side of ["a", "b"] as const)
      if (e.kind === "fight" && e.kills.filter((k) => k.side === side).length >= 5)
        out.push({ time: beat.end, kind: "ace", side, beat });
  }
  return out.sort((x, y) => x.time - y.time);
}

/** Vantagem de ouro em `t`, chegando ao valor de cada lance em 0,6 s. */
export function goldAt(script: Script, t: number): number {
  let gold = 0;
  for (const b of script.beats) {
    if (b.at > t) break;
    const k = Math.min(1, (t - b.at) / 0.6);
    gold += (b.event.gold - gold) * (1 - (1 - k) ** 3);
  }
  return gold;
}

interface Internal extends Scene {
  _deaths: Map<string, [number, number][]>;
  /** Qual torre da rota cada lance de torre derruba, de fora para dentro. */
  _towers: Map<Beat, number>;
  _who: Record<SideId, Set<Role>>[];
  _beat: number;
  _hits: number;
}

export function createScene(script: Script, effects: boolean): Scene {
  const scene: Internal = {
    script,
    effects,
    t: 0,
    players: (["a", "b"] as const).flatMap((side) =>
      ROLES.map((role, i) => ({
        side, role, x: BASE[side][0] + (i - 2) * 2, y: BASE[side][1], dead: false, fighting: false, hitAt: 0,
      })),
    ),
    camera: { x: 50, y: 50, zoom: 1 },
    fallen: new Set(),
    inhibitors: new Set(),
    pit: null,
    bolts: [],
    rings: [],
    sparks: [],
    announcements: announcements(script),
    announcement: null,
    flash: 0,
    gold: 0,
    _deaths: deaths(script),
    _towers: indexTowers(script),
    _who: script.beats.map(participants),
    _beat: 0,
    _hits: 0,
  };
  return scene;
}

/** O lance em andamento em `t`, contando a viagem até ele. */
function activeBeat(script: Script, t: number): number {
  return script.beats.findIndex((b) => t >= b.start - b.travel && t < b.end + (b.event.kind === "nexus" ? 99 : 0));
}

function indexTowers(script: Script): Map<Beat, number> {
  const out = new Map<Beat, number>();
  const count = new Map<string, number>();
  for (const b of script.beats) {
    if (b.event.kind !== "tower") continue;
    // As do Nexus contam à parte, como "a-base".
    const id = `${other(b.event.side)}-${b.event.place}`;
    out.set(b, count.get(id) ?? 0);
    count.set(id, (count.get(id) ?? 0) + 1);
  }
  return out;
}

function placeOf(scene: Internal, beat: Beat): Point {
  const e = beat.event;
  const pit = PIT[e.kind];
  if (pit) return pit === "dragon" ? DRAGON : BARON;
  if (e.kind === "nexus") return NEXUS[other(e.side)];
  if (e.kind === "inhibitor") return INHIBITORS[other(e.side)][e.place as Lane];
  const n = scene._towers.get(beat) ?? 0;
  if (e.kind === "tower" && e.place === "base") return NEXUS_TOWERS[other(e.side)][Math.min(n, 1)];
  if (e.kind === "tower") return TOWERS[other(e.side)][e.place as Lane][Math.min(n, 2)];
  return PLACES[e.place];
}

const nearestRiver = (x: number, y: number) =>
  RIVER.reduce((best, p, i) => (Math.hypot(p[0] - x, p[1] - y) < Math.hypot(RIVER[best][0] - x, RIVER[best][1] - y) ? i : best), 0);

function target(scene: Internal, p: ScenePlayer, t: number): { x: number; y: number; speed: number } {
  const s = sign(p.side);
  const i = ROLES.indexOf(p.role);
  const phase = i * 1.3 + (p.side === "a" ? 0 : 0.7);
  const beat = scene.script.beats[scene._beat];
  const e = beat?.event;

  if (e?.kind === "nexus" && e.side === p.side && t >= beat.start - beat.travel) {
    // Cerco: o vencedor se abre em leque diante do Nexus inimigo.
    const [nx, ny] = NEXUS[other(p.side)];
    const a = -0.9 + i * 0.55;
    return { x: nx - s * Math.cos(a) * 11, y: ny + s * Math.cos(a - 0.8) * 11 + (i - 2) * 2, speed: 2.6 };
  }

  const who = beat ? scene._who[scene._beat][p.side] : null;
  if (beat && who?.has(p.role) && e!.kind !== "nexus") {
    const [px, py] = placeOf(scene, beat);
    const group = [...who];
    const o = (group.indexOf(p.role) - (group.length - 1) / 2) * 8.4;
    const attacking = STRUCTURE.has(e!.kind);
    let x = px - s * (attacking ? 3 : 6.2) + o * 0.72 + Math.sin(t * 6 + phase) * 1.1;
    let y = py + s * (attacking ? 3 : 6.2) + o * 0.72 + Math.cos(t * 5 + phase) * 1.1;
    let speed = 4.6;
    if (t > beat.at && PIT[e!.kind] && p.side !== e!.side) {
      // Quem perdeu o objetivo recua para a própria base.
      x -= s * 13;
      y += s * 13;
      speed = 3.4;
    } else if ((PIT[e!.kind] || e!.place === "river") && Math.hypot(x - p.x, y - p.y) > 17) {
      // Longe do objetivo, o caminho é pelo rio, de curva em curva.
      const from = nearestRiver(p.x, p.y);
      const to = nearestRiver(x, y);
      const here = RIVER[from];
      const step = Math.hypot(here[0] - p.x, here[1] - p.y) > 7 ? from : from + Math.sign(to - from);
      const [rx, ry] = RIVER[clamp(step, 0, RIVER.length - 1)];
      x = rx - s * 2.5 + o * 0.2;
      y = ry + s * 2.5 + o * 0.2;
      speed = 7;
    }
    // Jogo com muitos lances encurta a viagem: quem vai ao objetivo se apressa na mesma medida.
    if (PIT[e!.kind] && t <= beat.at) speed *= Math.max(1, 1.5 / beat.travel);
    return { x, y, speed };
  }

  // Sem lance: cada um na sua rota, empurrando conforme a vantagem.
  let [x, y] = HOME[p.side][p.role];
  if (p.role === "JUNGLE") [x, y] = JUNGLE_ROUTE[p.side][Math.floor(t / 2.3 + phase) % 4];
  const push = clamp(scene.gold / 900, -7, 7);
  const sway = Math.sin(t * 1.9 + phase) * 1.5;
  x += 0.7 * (push + sway * s);
  y -= 0.7 * (push + sway * s);
  return { x, y, speed: 2.4 };
}

function burst(scene: Scene, x: number, y: number, color: string, count: number, ring: number) {
  if (!scene.effects) return;
  scene.rings.push({ x, y, color, radius: ring, age: 0 });
  for (let i = 0; i < count; i++) {
    const a = Math.random() * Math.PI * 2;
    const f = 4 + Math.random() * 22;
    scene.sparks.push({ x, y, vx: Math.cos(a) * f, vy: Math.sin(a) * f, life: 0.4 + Math.random() * 0.6, color });
  }
}

function tick(scene: Internal, t: number, dt: number) {
  const { script } = scene;
  const before = scene.t;
  scene.t = t;
  scene._beat = activeBeat(script, t);
  const beat = script.beats[scene._beat];

  // O que aconteceu entre o quadro anterior e este.
  for (const b of script.beats) {
    b.killTimes.forEach((k, j) => {
      if (k <= before || k > t) return;
      const kill = b.event.kills[j];
      const victim = scene.players.find((p) => p.side === other(kill.side) && p.role === kill.victim)!;
      burst(scene, victim.x, victim.y, COLOR[victim.side], 22, 11);
      const killer = scene.players.find((p) => p.side === kill.side && p.role === kill.killer)!;
      if (scene.effects) scene.bolts.push({ from: killer, to: victim, side: kill.side, life: 0.28, width: 5 });
    });
    if (b.at > before && b.at <= t) {
      const e = b.event;
      if (STRUCTURE.has(e.kind)) {
        if (e.kind === "tower") scene.fallen.add(`${other(e.side)}-${e.place}-${scene._towers.get(b) ?? 0}`);
        burst(scene, ...placeOf(scene, b), "#d9c79a", 34, 16);
      }
      if (PIT[e.kind] === "dragon") burst(scene, ...DRAGON, DRAGON_COLOR, 30, 26);
      if (PIT[e.kind] === "baron") burst(scene, ...BARON, BARON_COLOR, 46, 34);
      if (e.kind === "nexus") {
        const [x, y] = NEXUS[other(e.side)];
        burst(scene, x, y, COLOR[other(e.side)], 110, 90);
        burst(scene, x, y, "#ffffff", 50, 60);
        if (scene.effects) scene.flash = 1;
      }
    }
  }
  scene.pit = beat && t < beat.at ? PIT[beat.event.kind] ?? null : null;
  const minute = minuteAt(script, t);
  scene.inhibitors = new Set(
    script.beats
      .filter((b) => b.event.kind === "inhibitor" && b.at <= t && minute < b.event.minute + INHIBITOR_BACK)
      .map((b) => `${other(b.event.side)}-${b.event.place}`),
  );
  scene.gold = goldAt(script, t);

  for (const p of scene.players) {
    const spans = scene._deaths.get(key(p.side, p.role)) ?? [];
    const dead = spans.some(([die, back]) => t >= die && t < back);
    if (p.dead && !dead) [p.x, p.y] = BASE[p.side];
    p.dead = dead;
    p.fighting = !!beat && scene._who[scene._beat][p.side].has(p.role);
    if (dead) continue;
    const goal = target(scene, p, t);
    const q = 1 - Math.exp(-dt * (scene.effects ? goal.speed : 60));
    p.x = clamp(p.x + (clamp(goal.x, 6, 94) - p.x) * q, 0, 100);
    p.y = clamp(p.y + (clamp(goal.y, 6, 92) - p.y) * q, 0, 100);
  }

  // Golpes trocados numa luta, com limite de clarões por jogador.
  const e = beat?.event;
  if (scene.effects && e && (e.kind === "fight" || e.kind === "baron") && t >= beat.start && t < beat.end) {
    scene._hits -= dt;
    if (scene._hits < 0) {
      scene._hits = 0.07;
      const side: SideId = Math.random() < 0.5 ? "a" : "b";
      const from = scene.players.filter((p) => p.side === side && p.fighting && !p.dead);
      const to = scene.players.filter((p) => p.side !== side && p.fighting && !p.dead);
      if (from.length && to.length) {
        const a = from[Math.floor(Math.random() * from.length)];
        const b = to[Math.floor(Math.random() * to.length)];
        if (Math.hypot(a.x - b.x, a.y - b.y) < 26) {
          scene.bolts.push({ from: a, to: b, side, life: 0.16, width: 2 });
          if (t - b.hitAt >= HIT_EVERY) b.hitAt = t;
        }
      }
    }
  }

  // Câmera: aproxima nos lances, volta ao mapa inteiro entre eles.
  let goal = { x: 50, y: 50, zoom: 1 };
  if (scene.effects && beat) {
    const kind = beat.event.kind;
    const [x, y] = placeOf(scene, beat);
    const big = beat.event.kills.length > 3 || kind === "baron";
    if (kind === "nexus") goal = t < beat.at + 0.4 ? { x, y, zoom: 1.5 } : goal;
    else if (t < beat.end) goal = { x, y, zoom: kind === "fight" ? (big ? 1.42 : 1.22) : STRUCTURE.has(kind) ? 1.2 : 1.25 };
  }
  const q = 1 - Math.exp(-dt * 3.4);
  scene.camera = {
    x: scene.camera.x + (goal.x - scene.camera.x) * q,
    y: scene.camera.y + (goal.y - scene.camera.y) * q,
    zoom: scene.effects ? scene.camera.zoom + (goal.zoom - scene.camera.zoom) * q : 1,
  };

  for (const s of scene.sparks) {
    s.life -= dt;
    s.x += s.vx * dt;
    s.y += s.vy * dt;
    s.vx *= 0.95;
    s.vy *= 0.95;
  }
  scene.sparks = scene.sparks.filter((s) => s.life > 0);
  scene.rings.forEach((r) => (r.age += dt * 1.7));
  scene.rings = scene.rings.filter((r) => r.age < 1);
  scene.bolts.forEach((b) => (b.life -= dt));
  scene.bolts = scene.bolts.filter((b) => b.life > 0);
  scene.flash = Math.max(0, scene.flash - dt / 0.9);

  const shown = scene.announcements.filter((a) => a.time <= t).at(-1) ?? null;
  scene.announcement = shown && (t - shown.time < ANNOUNCE_FOR || shown.kind === "nexus") ? shown : null;
}

/** Avança a cena até `t`, em passos curtos mesmo quando o quadro demorou. */
export function stepScene(scene: Scene, t: number, dt: number): void {
  const inner = scene as Internal;
  const steps = Math.max(1, Math.ceil(dt / STEP));
  for (let i = 1; i <= steps; i++) tick(inner, t - dt + (dt * i) / steps, dt / steps);
}

export { COLOR, BARON_COLOR, DRAGON_COLOR };
