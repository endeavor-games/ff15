import test from "node:test";
import assert from "node:assert/strict";
import { quickMatch, worldMatch } from "../../lib/match.ts";
import { worldTeamNames } from "../../lib/bracket.ts";
import { en } from "../../lib/i18n/en.ts";
import { pt } from "../../lib/i18n/pt.ts";
import { seasons, state, teams, won } from "./world.mjs";

const names = worldTeamNames(teams, seasons, pt);
const game = (game_number, winner_name, loser_name) => ({
  game_number, winner_name, loser_name, duration_min: 31, kills_winner: 22, kills_loser: 14,
  acts: [
    { phase: "early", title: "Fase de Rotas & Early Game", description: "a" },
    { phase: "mid", title: "Controle de Objetivos Neutros", description: "b" },
    { phase: "late", title: "Luta Decisiva & Queda do Nexus", description: "c" },
  ],
});
const asB = {
  ...won("SF1", "SEMIS", 1, 0, 0),
  games_narrative: [game(1, "Seu time", "T1"), game(2, "T1", "Seu time"), game(3, "Seu time", "T1")],
};

test("seu time fica sempre à esquerda", () => {
  const v = worldMatch(asB, state("SEMIS"), names, pt);
  assert.equal(v.title, "Vitória");
  assert.deepEqual(v.a, { name: "Seu time", score: 2, details: "nota 82, entrosamento 54" });
  assert.deepEqual(v.b, { name: "T1, 2023", score: 1, details: "nota 100, entrosamento 88" });
});

test("cada jogo diz o vencedor e os abates na ordem dos lados", () => {
  const [g1, g2] = worldMatch(asB, state("SEMIS"), names, pt).games;
  assert.equal(g1.winner, "Seu time");
  assert.deepEqual(g1.kills, [22, 14]);
  assert.equal(g2.winner, "T1, 2023");
  assert.deepEqual(g2.kills, [14, 22]);
  assert.deepEqual(g1.acts.map((a) => a.title), ["Rotas", "Objetivos", "Luta final"]);
});

test("o vencedor não depende do nome gravado no Mundial", () => {
  const old = { ...asB, games_narrative: [game(1, "Seu Time", "TONE"), game(2, "TONE", "Seu Time"), game(3, "Seu Time", "TONE")] };
  assert.deepEqual(worldMatch(old, state("SEMIS"), names, pt).games.map((g) => g.winner), ["Seu time", "T1, 2023", "Seu time"]);
  const lost = { ...asB, winner_id: 1, games_narrative: [game(1, "TONE", "Seu Time")] };
  assert.deepEqual(worldMatch(lost, state("SEMIS"), names, pt).games.map((g) => g.winner), ["T1, 2023"]);
});

test("derrota e jogo dos outros têm título próprio", () => {
  assert.equal(worldMatch(won("QF1", "QUARTERS", 0, 1, 1), state("SEMIS"), names, pt).title, "Derrota");
  assert.equal(worldMatch(won("QF2", "QUARTERS", 1, 2, 1), state("SEMIS"), names, pt).title, "T1, 2023 venceu");
});

test("sem detalhes dos jogos sobra o texto corrido, sem símbolos", () => {
  const v = worldMatch(
    { ...won("QF1", "QUARTERS", 0, 1, 0), narrative_log: ["• Rotas: x", "🏆 Resultado da Série: y"] }, state("SEMIS"), names, pt);
  assert.equal(v.games.length, 0);
  assert.deepEqual(v.log, ["Rotas: x", "Resultado da Série: y"]);
});

const t1 = { id: 1, name: "T1, LCK 2023" };
const t1Next = { id: 2, name: "T1, LCK 2024" };
const quick = {
  match_id: 1, seed: 1, winner_team_season_id: 2, wins_a: 1, wins_b: 2,
  chemistry_modifier_a: 0.0213, chemistry_modifier_b: 0,
  games: [2, 1, 2].map((id, i) => ({ game_number: i + 1, blue_side_team_season_id: 1, winner_team_season_id: id })),
  games_narrative: [1, 2, 3].map((n) => game(n, "T1", "T1")),
  narrative_log: [],
};

test("partida rápida: o vencedor vem do id, nunca da sigla", () => {
  const v = quickMatch(quick, t1, t1Next, pt);
  assert.equal(v.title, "T1, LCK 2024 venceu");
  assert.deepEqual(v.games.map((g) => g.winner), ["T1, LCK 2024", "T1, LCK 2023", "T1, LCK 2024"]);
  assert.deepEqual(v.games[0].kills, [14, 22]);
  assert.deepEqual(v.games[1].kills, [22, 14]);
});

test("partida rápida: entrosamento é o efeito na força", () => {
  const v = quickMatch(quick, t1, t1Next, pt);
  assert.deepEqual(v.a, { name: "T1, LCK 2023", score: 1, details: "entrosamento: +2,1% na força" });
  assert.equal(v.b.details, "entrosamento: 0% na força");
  assert.equal(quickMatch({ ...quick, chemistry_modifier_b: -0.05 }, t1, t1Next, pt).b.details, "entrosamento: -5% na força");
});

const lineup = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"].map((role) => ({ role, handle: role, team: "T1", year: 2023 }));
const timeline = (side) => [
  { minute: 30, kind: "nexus", side, place: "base", kills: [], stolen: false, gold: side === "a" ? 1000 : -1000 },
];

test("partida do Mundial com lances pode ser assistida, com seu time azul", () => {
  const m = {
    ...asB,
    rosters: { a: lineup, b: lineup },
    games_narrative: asB.games_narrative.map((g, i) => ({ ...g, timeline: timeline(i === 1 ? "a" : "b") })),
  };
  const { live } = worldMatch(m, state("SEMIS"), names, pt);
  assert.equal(live.names.a, "Seu time");
  assert.equal(live.userIsA, true);
  assert.deepEqual(live.games.map((g) => g.winner), ["a", "b", "a"]);
});

test("partida antiga, sem lances, não pode ser assistida", () => {
  assert.equal(worldMatch(asB, state("SEMIS"), names, pt).live, null);
});

test("partida rápida com lances é vista do lado do primeiro time", () => {
  const m = {
    ...quick,
    rosters: { a: lineup, b: lineup },
    games_narrative: quick.games.map((g, i) => ({ ...quick.games_narrative[i], timeline: timeline(g.winner_team_season_id === 1 ? "a" : "b") })),
  };
  const { live } = quickMatch(m, t1, t1Next, pt);
  assert.equal(live.userIsA, false);
  assert.deepEqual(live.names, { a: "T1, LCK 2023", b: "T1, LCK 2024" });
  assert.deepEqual(live.games.map((g) => g.winner), ["b", "a", "b"]);
});

test("em inglês: título, detalhes dos lados e atos", () => {
  const inEnglish = worldTeamNames(teams, seasons, en);
  assert.equal(worldMatch(won("QF1", "QUARTERS", 0, 1, 1), state("SEMIS"), inEnglish, en).title, "Defeat");
  const v = worldMatch(
    { ...asB, games_narrative: [game(1, "Seu time", "T1")] }, state("SEMIS"), inEnglish, en);
  assert.equal(v.title, "Victory");
  assert.equal(v.a.details, "rating 82, chemistry 54");
  assert.deepEqual(v.games[0].acts.map((a) => a.title), ["Laning", "Objectives", "Final fight"]);
  const q = quickMatch({ ...quick, chemistry_modifier_a: 0.015 }, { id: 1, name: "T1" }, { id: 2, name: "Gen.G" }, en);
  assert.equal(q.title, "Gen.G won");
  assert.equal(q.a.details, "chemistry: +1.5% to strength");
});
