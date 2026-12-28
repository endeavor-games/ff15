import test from "node:test";
import assert from "node:assert/strict";
import { buildScript, eventLines, liveView, scoreAt } from "../../lib/live.ts";
import { en } from "../../lib/i18n/en.ts";
import { pt } from "../../lib/i18n/pt.ts";
import { common, largest, smallest } from "./live-games.mjs";
import { legacy } from "./live-legacy.mjs";

const ROLES = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];
const lineup = (handles, team) => handles.map((handle, i) => ({ role: ROLES[i], handle, team, year: 2024 }));
const rosters = {
  a: lineup(["BrokenBlade", "Razork", "Caps", "Elk", "Keria"], "G2 Esports"),
  b: lineup(["Kiin", "Canyon", "Chovy", "Peyz", "Lehends"], "Gen.G"),
};
const names = { a: "Seu time", b: "Gen.G" };
const narrative = (timeline, n = 1) => ({
  game_number: n, winner_name: "", loser_name: "", duration_min: 30, kills_winner: 0, kills_loser: 0, acts: [], timeline,
});
const view = (timelines, swap = false) => liveView(names, rosters, timelines.map((t, i) => narrative(t, i + 1)), swap, true);
const script = (t) => buildScript(view([t]).games[0]);
const sum = (t, side) => t.reduce((n, e) => n + e.kills.filter((k) => k.side === side).length, 0);

test("cada jogo cabe entre 25 e 40 segundos e os tempos só avançam", () => {
  for (const t of [common, smallest, largest]) {
    const s = script(t);
    assert.ok(s.duration >= 25 && s.duration <= 40, `${s.duration}`);
    let last = 0;
    for (const b of s.beats) {
      assert.ok(b.start - b.travel >= last - 1e-9, "a viagem começa depois do lance anterior");
      assert.ok(b.end > b.start && b.end <= s.duration);
      b.killTimes.forEach((k) => assert.ok(k >= b.start && k <= b.end));
      last = b.end;
    }
  }
});

test("no fim, o placar é a soma dos lances", () => {
  const s = script(common);
  const end = scoreAt(s, s.duration);
  assert.deepEqual(end.kills, { a: sum(common, "a"), b: sum(common, "b") });
  for (const side of ["a", "b"]) {
    assert.equal(end.towers[side], common.filter((e) => e.kind === "tower" && e.side === side).length);
    assert.equal(end.dragons[side], common.filter((e) => e.kind === "dragon" && e.side === side).length);
    const k = ROLES.map((r) => end.players[side][r].k).reduce((x, y) => x + y);
    const d = ROLES.map((r) => end.players[side][r].d).reduce((x, y) => x + y);
    assert.equal(k, sum(common, side));
    assert.equal(d, sum(common, side === "a" ? "b" : "a"));
  }
  assert.equal(end.gold, common.at(-1).gold);
  assert.equal(end.log.length, sum(common, "a") + sum(common, "b") + common.filter((e) => e.kind !== "fight").length);
});

test("antes do primeiro lance tudo está zerado", () => {
  const start = scoreAt(script(common), 0);
  assert.deepEqual([start.kills, start.towers, start.dragons, start.gold, start.minute, start.log], [
    { a: 0, b: 0 }, { a: 0, b: 0 }, { a: 0, b: 0 }, 0, 0, [],
  ]);
});

test("o relógio nunca anda para trás e termina no minuto do Nexus", () => {
  const s = script(largest);
  let last = -1;
  for (let t = 0; t <= s.duration; t += 0.1) {
    const { minute } = scoreAt(s, t);
    assert.ok(minute >= last);
    last = minute;
  }
  assert.equal(scoreAt(s, s.duration).minute, largest.at(-1).minute);
});

test("com seu time no lado B, os lados e o ouro são trocados", () => {
  const [plain] = view([common]).games;
  const [swapped] = view([common], true).games;
  assert.equal(swapped.winner, plain.winner === "a" ? "b" : "a");
  assert.equal(swapped.events.at(-1).gold, -plain.events.at(-1).gold);
  assert.deepEqual(
    swapped.events.flatMap((e) => e.kills.map((k) => k.side)),
    plain.events.flatMap((e) => e.kills.map((k) => (k.side === "a" ? "b" : "a"))),
  );
});

test("sem elenco ou sem lances não há partida para assistir", () => {
  const games = [narrative(common)];
  assert.equal(liveView(names, undefined, games, false, true), null);
  assert.equal(liveView(names, { ...rosters, b: rosters.b.slice(1) }, games, false, true), null);
  assert.equal(liveView(names, rosters, [narrative([])], false, true), null);
  assert.equal(liveView(names, rosters, [{ ...narrative([]), timeline: undefined }], false, true), null);
});

test("os lances viram frases", () => {
  const events = [
    { minute: 3, kind: "fight", side: "a", place: "top", kills: [{ side: "a", killer: "JUNGLE", victim: "JUNGLE", assists: [] }], stolen: false, gold: 300 },
    { minute: 6, kind: "dragon", side: "a", place: "river", kills: [], stolen: false, gold: 600 },
    { minute: 22, kind: "baron", side: "b", place: "river", kills: [], stolen: true, gold: -1200 },
    { minute: 25, kind: "tower", side: "b", place: "mid", kills: [], stolen: false, gold: -1850 },
    { minute: 27, kind: "nexus", side: "b", place: "base", kills: [], stolen: false, gold: -2000 },
  ];
  const live = view([events]);
  const s = buildScript(live.games[0]);
  assert.deepEqual(s.beats.flatMap((b) => eventLines(b, live, pt)).map((l) => l.text), [
    "Razork eliminou Canyon",
    "Seu time abateu o dragão",
    "Gen.G roubou o Barão",
    "Gen.G derrubou uma torre",
    "Gen.G destruiu o Nexus",
  ]);
  assert.deepEqual(s.beats.flatMap((b) => eventLines(b, live, pt)).map((l) => l.side), ["a", "a", "b", "b", "b"]);
});

/** Tamanho de cada lance antes desta mudança, em segundos, sem escala. */
const TODAY = { fight: 0.55, baron: 1.05, dragon: 1.1, herald: 1.1, elder: 1.1, tower: 0.7, inhibitor: 0.7, nexus: 2 };

test("jogo que cabe em 40 segundos não encolhe nenhum lance", () => {
  for (const t of [smallest, legacy]) {
    for (const b of script(t).beats) {
      const n = b.event.kind === "fight" || b.event.kind === "baron" ? b.event.kills.length : 0;
      const today = TODAY[b.event.kind] + n * 0.42 + (b.event.kind === "fight" && ["a", "b"].some((x) => b.event.kills.filter((k) => k.side === x).length >= 5) ? 0.5 : 0);
      assert.ok(b.end - b.start >= today - 1e-9, `${b.event.kind} ${b.end - b.start} < ${today}`);
    }
  }
});

test("jogo longo junta lutas próximas antes de encolher", () => {
  const s = script(largest);
  assert.ok(s.beats.length < largest.length, "lutas juntas");
  assert.equal(s.beats.reduce((n, b) => n + b.event.kills.length, 0), sum(largest, "a") + sum(largest, "b"));
});

test("as estruturas e os objetivos novos viram frases", () => {
  const ev = (minute, kind, place, side = "a") => ({ minute, kind, side, place, kills: [], stolen: false, gold: 0 });
  const events = [
    ev(15, "herald", "river"),
    ev(24, "inhibitor", "top"),
    ev(25, "inhibitor", "mid"),
    ev(26, "inhibitor", "bot"),
    ev(31, "elder", "river", "b"),
    ev(33, "tower", "base"),
    ev(34, "nexus", "base"),
  ];
  const live = view([events]);
  const s = buildScript(live.games[0]);
  assert.deepEqual(s.beats.flatMap((b) => eventLines(b, live, pt)).map((l) => l.text), [
    "Seu time abateu o Arauto",
    "Seu time derrubou o inibidor do topo",
    "Seu time derrubou o inibidor do meio",
    "Seu time derrubou o inibidor de baixo",
    "Gen.G abateu o Dragão Ancião",
    "Seu time derrubou uma torre do Nexus",
    "Seu time destruiu o Nexus",
  ]);
});

test("os lances em inglês, também no registro do placar", () => {
  const ev = (kind, place, stolen = false, kills = []) => ({ minute: 20, kind, side: "a", place, kills, stolen, gold: 0 });
  const events = [
    ev("fight", "top", false, [{ side: "a", killer: "JUNGLE", victim: "JUNGLE", assists: [] }]),
    ev("dragon", "river"), ev("herald", "river"), ev("elder", "river"), ev("baron", "river"), ev("baron", "river", true),
    ev("tower", "mid"), ev("tower", "base"),
    ev("inhibitor", "top"), ev("inhibitor", "mid"), ev("inhibitor", "bot"), ev("nexus", "base"),
  ];
  const live = liveView({ a: "T1", b: "Gen.G" }, rosters, [narrative(events)], false, false);
  const s = buildScript(live.games[0]);
  const expected = [
    "Razork killed Canyon",
    "T1 took the dragon",
    "T1 took the Herald",
    "T1 took the Elder Dragon",
    "T1 took Baron",
    "T1 stole Baron",
    "T1 destroyed a turret",
    "T1 destroyed a Nexus turret",
    "T1 destroyed the top inhibitor",
    "T1 destroyed the mid inhibitor",
    "T1 destroyed the bot inhibitor",
    "T1 destroyed the Nexus",
  ];
  assert.deepEqual(s.beats.flatMap((b) => eventLines(b, live, en)).map((l) => l.text), expected);
  assert.deepEqual(scoreAt(s, s.duration, live, en).log.map((l) => l.text), expected);
});

test("a torre do Nexus conta no placar e o Ancião não conta como dragão", () => {
  const ev = (minute, kind, place) => ({ minute, kind, side: "a", place, kills: [], stolen: false, gold: 0 });
  const s = script([ev(31, "elder", "river"), ev(33, "tower", "base"), ev(34, "nexus", "base")]);
  const end = scoreAt(s, s.duration);
  assert.deepEqual([end.towers, end.dragons], [{ a: 1, b: 0 }, { a: 0, b: 0 }]);
});

test("partida antiga, só com os tipos de antes, dá o mesmo roteiro de antes", () => {
  const s = script(legacy);
  assert.equal(s.beats.length, 14);
  assert.ok(Math.abs(s.duration - 35.61) < 1e-6, `${s.duration}`);
});
