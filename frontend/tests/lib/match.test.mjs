import test from "node:test";
import assert from "node:assert/strict";
import { worldMatch } from "../../lib/match.ts";
import { worldTeamNames } from "../../lib/bracket.ts";
import { seasons, state, teams, won } from "./world.mjs";

const names = worldTeamNames(teams, seasons);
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
  games_narrative: [game(1, "Seu Time", "T1"), game(2, "T1", "Seu Time"), game(3, "Seu Time", "T1")],
};

test("seu time fica sempre à esquerda", () => {
  const v = worldMatch(asB, state("SEMIS"), names);
  assert.equal(v.title, "Vitória");
  assert.deepEqual(v.a, { name: "Seu time", score: 2, details: "nota 82, entrosamento 54" });
  assert.deepEqual(v.b, { name: "T1, 2023", score: 1, details: "nota 100, entrosamento 88" });
});

test("cada jogo diz o vencedor e os abates na ordem dos lados", () => {
  const [g1, g2] = worldMatch(asB, state("SEMIS"), names).games;
  assert.equal(g1.winner, "Seu time");
  assert.deepEqual(g1.kills, [22, 14]);
  assert.equal(g2.winner, "T1, 2023");
  assert.deepEqual(g2.kills, [14, 22]);
  assert.deepEqual(g1.acts.map((a) => a.title), ["Rotas", "Objetivos", "Luta final"]);
});

test("derrota e jogo dos outros têm título próprio", () => {
  assert.equal(worldMatch(won("QF1", "QUARTERS", 0, 1, 1), state("SEMIS"), names).title, "Derrota");
  assert.equal(worldMatch(won("QF2", "QUARTERS", 1, 2, 1), state("SEMIS"), names).title, "T1, 2023 venceu");
});

test("sem detalhes dos jogos sobra o texto corrido, sem símbolos", () => {
  const v = worldMatch(
    { ...won("QF1", "QUARTERS", 0, 1, 0), narrative_log: ["• Rotas: x", "🏆 Resultado da Série: y"] }, state("SEMIS"), names);
  assert.equal(v.games.length, 0);
  assert.deepEqual(v.log, ["Rotas: x", "Resultado da Série: y"]);
});
