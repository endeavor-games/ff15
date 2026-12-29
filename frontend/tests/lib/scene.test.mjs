import test from "node:test";
import assert from "node:assert/strict";
import { buildScript, liveView } from "../../lib/live.ts";
import { createScene, stepScene } from "../../lib/scene.ts";
import { DRAGON, INHIBITORS, NEXUS_TOWERS, RIVER } from "../../lib/arena.ts";
import { common, largest, smallest } from "./live-games.mjs";

const ROLES = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];
const lineup = ROLES.map((role) => ({ role, handle: role, team: "x", year: 2024 }));
const script = (t) =>
  buildScript(liveView({ a: "A", b: "B" }, { a: lineup, b: lineup }, [{ game_number: 1, timeline: t }], false, true).games[0]);
const dist = ([x, y], p) => Math.hypot(x - p.x, y - p.y);
const who = (scene, side, role) => scene.players.find((p) => p.side === side && p.role === role);

/** Roda o jogo e chama `look(scene, t)` a cada quadro. */
function play(timeline, { effects = true, dt = 1 / 60, look = () => {} } = {}) {
  const s = script(timeline);
  const scene = createScene(s, effects);
  for (let t = 0; t <= s.duration; t += dt) {
    stepScene(scene, t, dt);
    look(scene, t, s);
  }
  return { scene, s };
}

test("ninguém sai do mapa nem fica sem posição", () => {
  for (const timeline of [common, smallest, largest]) {
    for (const dt of [1 / 60, 0.25]) {
      play(timeline, {
        dt,
        look: (scene) =>
          scene.players.forEach((p) => assert.ok(p.x >= 0 && p.x <= 100 && p.y >= 0 && p.y <= 100, `${p.x},${p.y}`)),
      });
    }
  }
});

test("os dois times chegam ao dragão antes de ele cair", () => {
  for (const timeline of [common, smallest, largest]) {
    const s = script(timeline);
    for (const beat of s.beats.filter((b) => b.event.kind === "dragon")) {
      const scene = createScene(s, true);
      for (let t = 0; t <= beat.at; t += 1 / 60) stepScene(scene, t, 1 / 60);
      for (const side of ["a", "b"]) {
        const near = scene.players.filter((p) => p.side === side && !p.dead && dist(DRAGON, p) < 16);
        assert.ok(near.length >= 2, `${side} tem ${near.length} perto do dragão`);
      }
    }
  }
});

test("quem vai ao objetivo passa pelo rio", () => {
  const s = script(common);
  // No primeiro dragão, o caçador pode já estar ao lado dele.
  const beat = s.beats.filter((b) => b.event.kind === "dragon")[1];
  const scene = createScene(s, true);
  const crossed = { a: false, b: false };
  for (let t = 0; t <= beat.at; t += 1 / 60) {
    stepScene(scene, t, 1 / 60);
    if (t < beat.start - beat.travel) continue;
    for (const side of ["a", "b"]) {
      const jungler = who(scene, side, "JUNGLE");
      if (RIVER.some((r) => dist(r, jungler) < 9)) crossed[side] = true;
    }
  }
  assert.deepEqual(crossed, { a: true, b: true });
});

test("quem perdeu o dragão recua", () => {
  const s = script(common);
  const beat = s.beats.find((b) => b.event.kind === "dragon");
  const loser = beat.event.side === "a" ? "b" : "a";
  const scene = createScene(s, true);
  const mean = () => {
    const alive = scene.players.filter((p) => p.side === loser && p.fighting);
    return alive.reduce((n, p) => n + dist(DRAGON, p), 0) / alive.length;
  };
  let t = 0;
  for (; t <= beat.at; t += 1 / 60) stepScene(scene, t, 1 / 60);
  const before = mean();
  for (; t <= beat.at + 0.5; t += 1 / 60) stepScene(scene, t, 1 / 60);
  assert.ok(mean() > before + 3, `${before} -> ${mean()}`);
});

test("quem age num lance está vivo quando ele começa", () => {
  for (const timeline of [common, smallest, largest]) {
    const s = script(timeline);
    const scene = createScene(s, true);
    let next = 0;
    for (let t = 0; t <= s.duration; t += 1 / 60) {
      stepScene(scene, t, 1 / 60);
      while (next < s.beats.length && s.beats[next].start <= t) {
        for (const k of s.beats[next].event.kills) {
          const other = k.side === "a" ? "b" : "a";
          for (const [side, role] of [[k.side, k.killer], [other, k.victim], ...k.assists.map((r) => [k.side, r])])
            assert.equal(who(scene, side, role).dead, false, `${side} ${role} morto no lance ${next}`);
        }
        next++;
      }
    }
  }
});

test("sem efeitos não há câmera, partículas nem clarão", () => {
  play(largest, {
    effects: false,
    look: (scene) => {
      assert.equal(scene.camera.zoom, 1);
      assert.deepEqual([scene.bolts.length, scene.rings.length, scene.sparks.length, scene.flash], [0, 0, 0, 0]);
    },
  });
});

test("ninguém pisca mais de três vezes por segundo", () => {
  const hits = new Map();
  play(largest, {
    look: (scene) =>
      scene.players.forEach((p) => {
        const list = hits.get(p) ?? [];
        if (p.hitAt !== list.at(-1)) list.push(p.hitAt);
        hits.set(p, list);
      }),
  });
  let total = 0;
  for (const list of hits.values()) {
    const times = list.filter((x) => x > 0);
    total += times.length;
    times.forEach((t, i) => assert.ok(times.filter((u) => u >= t && u < t + 1).length <= 3, `${i}`));
  }
  assert.ok(total > 20, "as lutas têm golpes");
});

test("só lances grandes viram anúncio", () => {
  const { scene, s } = play(common);
  const kinds = scene.announcements.map((a) => `${a.kind}:${a.side}`);
  const firstDragons = new Set(s.beats.filter((b) => b.event.kind === "dragon").map((b) => b.event.side)).size;
  const firstKill = s.beats.find((b) => b.killTimes.length);
  assert.deepEqual(
    scene.announcements.filter((a) => a.kind === "firstKill").map((a) => a.time),
    [firstKill.killTimes[0]],
  );
  assert.equal(kinds.filter((k) => k.startsWith("dragon")).length, firstDragons);
  assert.equal(kinds.filter((k) => k.startsWith("baron")).length, s.beats.filter((b) => b.event.kind === "baron").length);
  assert.equal(kinds.at(-1), `nexus:${s.beats.at(-1).event.side}`);
  assert.ok(kinds.every((k) => /^(firstKill|dragon|baron|ace|nexus):/.test(k)));
});

test("o anúncio some depois de um tempo e um novo troca o anterior", () => {
  const { scene } = play(common);
  assert.equal(scene.announcement?.kind, "nexus");
  const s = script(common);
  const fresh = createScene(s, true);
  const first = scene.announcements[0];
  for (let t = 0; t <= first.time + 3; t += 1 / 60) stepScene(fresh, t, 1 / 60);
  assert.notEqual(fresh.announcement?.time, first.time);
});

const structures = (side) => [
  { minute: 12, kind: "tower", side, place: "top", kills: [], stolen: false, gold: 0 },
  { minute: 16, kind: "tower", side, place: "top", kills: [], stolen: false, gold: 0 },
  { minute: 20, kind: "tower", side, place: "top", kills: [], stolen: false, gold: 0 },
  { minute: 20.5, kind: "inhibitor", side, place: "top", kills: [], stolen: false, gold: 0 },
  { minute: 21, kind: "tower", side, place: "base", kills: [], stolen: false, gold: 0 },
  { minute: 21.4, kind: "tower", side, place: "base", kills: [], stolen: false, gold: 0 },
  { minute: 30, kind: "fight", side, place: "mid", kills: [{ side, killer: "MID", victim: "MID", assists: [] }], stolen: false, gold: 0 },
  { minute: 31, kind: "nexus", side, place: "base", kills: [], stolen: false, gold: 0 },
];

test("quem derruba um inibidor ou uma torre do Nexus vai até ela", () => {
  const s = script(structures("a"));
  const scene = createScene(s, true);
  const near = { inhibitor: INHIBITORS.b.top, base: NEXUS_TOWERS.b[0] };
  const seen = { inhibitor: false, base: false };
  for (let t = 0; t <= s.duration; t += 1 / 60) {
    stepScene(scene, t, 1 / 60);
    for (const b of s.beats) {
      const key = b.event.kind === "inhibitor" ? "inhibitor" : b.event.place === "base" && b.event.kind === "tower" ? "base" : null;
      if (key && Math.abs(t - b.at) < 1 / 60 && b === s.beats.find((x) => x.event.place === b.event.place && x.event.kind === b.event.kind))
        seen[key] ||= scene.players.some((p) => p.side === "a" && !p.dead && dist(near[key], p) < 12);
    }
  }
  assert.deepEqual(seen, { inhibitor: true, base: true });
});

test("o inibidor aparece caído e volta depois de 5 minutos de jogo", () => {
  const s = script(structures("a"));
  const scene = createScene(s, true);
  const inhibitor = s.beats.find((b) => b.event.kind === "inhibitor");
  const fight = s.beats.find((b) => b.event.kind === "fight");
  let down = false;
  for (let t = 0; t <= s.duration; t += 1 / 60) {
    stepScene(scene, t, 1 / 60);
    if (t > inhibitor.at && t < inhibitor.at + 0.5) down ||= scene.inhibitors.has("b-top");
    if (t > fight.start) assert.equal(scene.inhibitors.has("b-top"), false, "voltou aos 25:30");
  }
  assert.ok(down);
  assert.ok(scene.fallen.has("b-base-0") && scene.fallen.has("b-base-1"));
});

test("com seu time no lado B, o inibidor caído fica do lado de quem perdeu", () => {
  const s = buildScript(
    liveView({ a: "A", b: "B" }, { a: lineup, b: lineup }, [{ game_number: 1, timeline: structures("a") }], true, true).games[0],
  );
  const scene = createScene(s, true);
  const inhibitor = s.beats.find((b) => b.event.kind === "inhibitor");
  for (let t = 0; t <= inhibitor.at + 0.1; t += 1 / 60) stepScene(scene, t, 1 / 60);
  assert.ok(scene.inhibitors.has("a-top"));
});
