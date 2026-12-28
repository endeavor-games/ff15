import test from "node:test";
import assert from "node:assert/strict";
import { cardLabel, chemistryFacts, rerollText, runStatusLabel } from "../../lib/roster.ts";
import { en } from "../../lib/i18n/en.ts";
import { pt } from "../../lib/i18n/pt.ts";

const card = (extra) => ({
  player_season_id: 1, handle: "Faker", role: "MID", overall: 95, cohort_size: 10,
  team_name: "T1", season_year: 2024, season_split: "Spring", region_code: "KR",
  country: "KR", league: "LCK", ...extra,
});

test("cardLabel descreve a carta", () => {
  assert.equal(cardLabel(card(), pt), "Faker, Meio, nota 95, Desafiante, T1, LCK 2024");
});

test("cardLabel às cegas não revela nota nem elo", () => {
  const label = cardLabel(card({ overall: null }), pt);
  assert.equal(label, "Faker, Meio, nota oculta, T1, LCK 2024");
});

test("chemistryFacts conta país e equipe, do maior para o menor", () => {
  const cards = [
    card(), card({ team_name: "T1" }), card({ team_name: "Gen.G" }),
    card({ country: "BR", team_name: "LOUD" }), card({ country: "DK", team_name: "G2 Esports" }),
  ];
  assert.deepEqual(chemistryFacts(cards, pt), ["3 jogadores da Coreia do Sul", "2 jogadores da equipe T1"]);
});

test("chemistryFacts põe país antes de equipe no empate e ignora país desconhecido", () => {
  const cards = [
    card({ team_name: "A" }), card({ team_name: "A" }), card({ country: null, team_name: "B" }),
    card({ country: null, team_name: "C" }), card({ country: "BR", team_name: "D" }),
  ];
  assert.deepEqual(chemistryFacts(cards, pt), ["2 jogadores da Coreia do Sul", "2 jogadores da equipe A"]);
});

test("chemistryFacts sem relação", () => {
  const cards = ["KR", "BR", "CN", "US", "FR"].map((country, i) => card({ country, team_name: `Time ${i}` }));
  assert.deepEqual(chemistryFacts(cards, pt), ["Nenhum jogador em comum de país ou equipe"]);
});

test("rerollText conta as trocas", () => {
  assert.equal(rerollText(3, pt), "Restam 3 trocas até o fim do draft");
  assert.equal(rerollText(1, pt), "Resta 1 troca até o fim do draft");
  assert.equal(rerollText(0, pt), "Você já usou as 3 trocas");
});

test("runStatusLabel traduz cada estado", () => {
  assert.equal(runStatusLabel("DRAFTING", pt), "Draft em andamento");
  assert.equal(runStatusLabel("ROSTER_LOCKED", pt), "Time completo");
  assert.equal(runStatusLabel("TOURNAMENT_GROUPS", pt), "Mundial, fase de grupos");
  assert.equal(runStatusLabel("TOURNAMENT_PLAYOFFS", pt), "Mundial, mata-mata");
  assert.equal(runStatusLabel("COMPLETED", pt), "Mundial encerrado");
  assert.equal(runStatusLabel("ABANDONED", pt), "Encerrado");
});

test("a carta em inglês", () => {
  assert.equal(cardLabel(card(), en), "Faker, Mid, rating 95, Challenger, T1, LCK 2024");
  assert.equal(cardLabel(card({ overall: null }), en), "Faker, Mid, hidden rating, T1, LCK 2024");
});

test("trocas e estado do draft em inglês", () => {
  assert.equal(rerollText(1, en), "1 reroll left for this draft");
  assert.equal(rerollText(2, en), "2 rerolls left for this draft");
  assert.equal(rerollText(0, en), "You have used all 3 rerolls");
  assert.equal(runStatusLabel("TOURNAMENT_GROUPS", en), "Worlds, group stage");
  assert.equal(runStatusLabel("NOVO", en), "NOVO");
});

test("o país do entrosamento vira frase nos dois idiomas", () => {
  assert.equal(en.draft.fromCountry(3, "KR"), "3 players from South Korea");
  assert.equal(en.draft.fromCountry(2, "US"), "2 players from the United States");
  assert.equal(en.draft.fromCountry(2, "NL"), "2 players from the Netherlands");
  assert.equal(en.draft.fromCountry(2, "Philippines"), "2 players from the Philippines");
  assert.equal(en.draft.fromCountry(2, "United Kingdom"), "2 players from the United Kingdom");
  assert.equal(en.draft.fromCountry(2, "Terra Desconhecida"), "2 players from Terra Desconhecida");
  assert.match(en.draft.fromCountry(2, "XX"), /^2 players from \S/);
  assert.equal(pt.draft.fromCountry(2, "XX"), "2 jogadores de XX");
});
