import test from "node:test";
import assert from "node:assert/strict";
import { leagueRounds, playLabel, seasonLabel, teamLabel, worldOutcome, worldRounds, worldStatus, worldTeamNames } from "../../lib/bracket.ts";
import { en } from "../../lib/i18n/en.ts";
import { pt } from "../../lib/i18n/pt.ts";
import { match, seasons, state, teams, won } from "./world.mjs";

const names = worldTeamNames(teams, seasons, pt);
const quarters = [
  won("QF1", "QUARTERS", 0, 4, 0), won("QF2", "QUARTERS", 1, 5, 1),
  won("QF3", "QUARTERS", 2, 6, 6), won("QF4", "QUARTERS", 3, 7, 3),
];

test("nomes: seu time, adversário com ano e sigla quando falta o cadastro", () => {
  assert.equal(names[0], "Seu time");
  assert.equal(names[1], "T1, 2023");
  assert.equal(names[2], "S2");
});

test("a chave do Mundial existe antes de os grupos acabarem", () => {
  const rounds = worldRounds(state("GROUPS"), names, pt);
  assert.deepEqual(rounds.map((r) => r.ties.length), [4, 2, 1]);
  assert.deepEqual(rounds.map((r) => r.format), ["MD3", "MD3", "MD5"]);
  assert.equal(rounds[0].ties[0].a, null);
});

test("a chave do Mundial mostra placar e vencedor", () => {
  const rounds = worldRounds(state("SEMIS", [...quarters, match("SF1", "SEMIS", 0, 1)]), names, pt);
  assert.deepEqual(rounds[0].ties[0].a, { name: "Seu time", isUser: true, score: 2, won: true });
  assert.deepEqual(rounds[0].ties[0].b, { name: "S4", isUser: false, score: 1, won: false });
  assert.deepEqual(rounds[1].ties[0].b, { name: "T1, 2023", isUser: false, score: null, won: false });
  assert.equal(rounds[1].ties[1].a, null);
});

test("na chave da liga cada quarta fica ao lado da semifinal que alimenta", () => {
  const tie = (slot, a, b, winner_id) => ({ slot, round: 1, team_a_id: a, team_b_id: b, winner_id, games_a: 2, games_b: 0 });
  const rounds = leagueRounds(
    [tie("QF1", 2, 6, 2), tie("QF2", 5, 3, 5), tie("SF1", 1, 5, 1), tie("SF2", 4, 2, 4), tie("F", 1, 4, 1)],
    { 1: "T1", 5: "Gen.G" }, pt);
  assert.deepEqual(rounds[0].ties.map((t) => t.id), ["QF2", "QF1"]);
  assert.deepEqual(rounds[1].ties[0].a, { name: "T1", isUser: false, score: 2, won: true });
  assert.equal(rounds[2].ties[0].a.name, "T1");
});

test("o botão diz o que será jogado", () => {
  assert.equal(playLabel(state("GROUPS", [], { current_round: 2 }), pt), "Jogar rodada 2");
  assert.equal(playLabel(state("QUARTERS"), pt), "Jogar quartas");
  assert.equal(playLabel(state("SEMIS"), pt), "Jogar semifinal");
  assert.equal(playLabel(state("FINALS"), pt), "Jogar final");
  assert.equal(playLabel(state("COMPLETED"), pt), null);
});

test("a linha de fase avisa quando seu time caiu", () => {
  assert.equal(worldStatus(state("GROUPS", [], { current_round: 2 }), pt), "Fase de grupos, rodada 2 de 3");
  assert.equal(worldStatus(state("SEMIS", quarters), pt), "Semifinais, MD3");
  const lost = [won("QF1", "QUARTERS", 0, 4, 4)];
  assert.equal(worldStatus(state("SEMIS", lost), pt), "Semifinais, MD3. Seu time foi eliminado.");
});

test("o fim diz quem ganhou e onde você parou", () => {
  const end = (champion_id, user_final_rank) => worldOutcome(state("COMPLETED", [], { champion_id, user_final_rank }), names, pt);
  assert.equal(end(0, "CAMPEÃO"), "Você é campeão mundial");
  assert.equal(end(1, "VICE-CAMPEÃO"), "T1, 2023 é campeão. Você perdeu a final.");
  assert.equal(end(1, "SEMIFINALISTA"), "T1, 2023 é campeão. Você parou na semifinal.");
  assert.equal(end(1, "QUARTAS DE FINAL"), "T1, 2023 é campeão. Você parou nas quartas.");
  assert.equal(worldOutcome(state("FINALS"), names, pt), null);
});

test("o split só aparece quando a liga teve mais de um no ano", () => {
  const spring = { ...seasons[0], season_name: "LCK 2024 Spring" };
  const summer = { ...seasons[0], id: 3, season_name: "LCK 2024 Summer" };
  assert.equal(teamLabel(spring, [spring, ...seasons]), "T1, LCK 2024");
  assert.equal(teamLabel(summer, [spring, summer]), "T1, LCK 2024 Summer");
  assert.equal(seasonLabel("LCK 2023 Spring", ["LCK 2023 Spring", "LCK 2024 Spring", "LPL 2023 Spring"]), "LCK 2023");
});

test("em inglês: nomes, chave, botão, fase e fim", () => {
  assert.equal(worldTeamNames(teams, seasons, en)[0], "Your team");
  const inEnglish = worldTeamNames(teams, seasons, en);
  assert.deepEqual(worldRounds(state("GROUPS"), inEnglish, en).map((r) => [r.title, r.format]),
    [["Quarterfinals", "Bo3"], ["Semifinals", "Bo3"], ["Final", "Bo5"]]);
  assert.equal(playLabel(state("GROUPS"), en), "Play round 1");
  assert.equal(worldStatus(state("SEMIS", [won("QF1", "QUARTERS", 0, 4, 4)]), en), "Semifinals, Bo3. Your team is out.");
  const lost = state("COMPLETED", [], { champion_id: 1, user_final_rank: "VICE-CAMPEÃO" });
  assert.equal(worldOutcome(lost, inEnglish, en), "T1, 2023 is the champion. You lost the final.");
});
