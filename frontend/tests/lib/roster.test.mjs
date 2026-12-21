import test from "node:test";
import assert from "node:assert/strict";
import { cardLabel, chemistryFacts, rerollText, runStatusLabel } from "../../lib/roster.ts";

const card = (extra) => ({
  player_season_id: 1, handle: "Faker", role: "MID", overall: 95, cohort_size: 10,
  team_name: "T1", season_year: 2024, season_split: "Spring", region_code: "KR",
  country: "KR", league: "LCK", ...extra,
});
const nome = (c) => ({ KR: "da Coreia do Sul", BR: "do Brasil" })[c] ?? `de ${c}`;

test("cardLabel descreve a carta", () => {
  assert.equal(cardLabel(card(), "Desafiante"), "Faker, Meio, nota 95, Desafiante, T1, LCK 2024");
});

test("cardLabel às cegas não revela nota nem elo", () => {
  const label = cardLabel(card({ overall: null }), "Às Cegas");
  assert.equal(label, "Faker, Meio, nota oculta, T1, LCK 2024");
});

test("chemistryFacts conta país e equipe, do maior para o menor", () => {
  const cards = [
    card(), card({ team_name: "T1" }), card({ team_name: "Gen.G" }),
    card({ country: "BR", team_name: "LOUD" }), card({ country: "DK", team_name: "G2 Esports" }),
  ];
  assert.deepEqual(chemistryFacts(cards, nome), ["3 jogadores da Coreia do Sul", "2 jogadores da equipe T1"]);
});

test("chemistryFacts põe país antes de equipe no empate e ignora país desconhecido", () => {
  const cards = [
    card({ team_name: "A" }), card({ team_name: "A" }), card({ country: null, team_name: "B" }),
    card({ country: null, team_name: "C" }), card({ country: "BR", team_name: "D" }),
  ];
  assert.deepEqual(chemistryFacts(cards, nome), ["2 jogadores da Coreia do Sul", "2 jogadores da equipe A"]);
});

test("chemistryFacts sem relação", () => {
  const cards = ["KR", "BR", "CN", "US", "FR"].map((country, i) => card({ country, team_name: `Time ${i}` }));
  assert.deepEqual(chemistryFacts(cards, nome), ["Nenhum jogador em comum de país ou equipe"]);
});

test("rerollText conta as trocas", () => {
  assert.equal(rerollText(3), "Restam 3 trocas até o fim do draft");
  assert.equal(rerollText(1), "Resta 1 troca até o fim do draft");
  assert.equal(rerollText(0), "Você já usou as 3 trocas");
});

test("runStatusLabel traduz cada estado", () => {
  assert.equal(runStatusLabel("DRAFTING"), "Draft em andamento");
  assert.equal(runStatusLabel("ROSTER_LOCKED"), "Time completo");
  assert.equal(runStatusLabel("TOURNAMENT_GROUPS"), "Mundial, fase de grupos");
  assert.equal(runStatusLabel("TOURNAMENT_PLAYOFFS"), "Mundial, mata-mata");
  assert.equal(runStatusLabel("COMPLETED"), "Mundial encerrado");
  assert.equal(runStatusLabel("ABANDONED"), "Encerrado");
});
