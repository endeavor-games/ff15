import test from "node:test";
import assert from "node:assert/strict";
import { getRankedTier } from "../../lib/tiers.ts";

test("getRankedTier mapeia corretamente os 9 elos por faixa de overall", () => {
  // Ferro: 0-20
  assert.equal(getRankedTier(0).id, "IRON");
  assert.equal(getRankedTier(20).id, "IRON");

  // Bronze: 21-30
  assert.equal(getRankedTier(21).id, "BRONZE");
  assert.equal(getRankedTier(30).id, "BRONZE");

  // Prata: 31-40
  assert.equal(getRankedTier(31).id, "SILVER");
  assert.equal(getRankedTier(40).id, "SILVER");

  // Ouro: 41-50
  assert.equal(getRankedTier(41).id, "GOLD");
  assert.equal(getRankedTier(50).id, "GOLD");

  // Platina: 51-60
  assert.equal(getRankedTier(51).id, "PLATINUM");
  assert.equal(getRankedTier(60).id, "PLATINUM");

  // Esmeralda: 61-70
  assert.equal(getRankedTier(61).id, "EMERALD");
  assert.equal(getRankedTier(70).id, "EMERALD");

  // Mestre: 71-80
  assert.equal(getRankedTier(71).id, "MASTER");
  assert.equal(getRankedTier(80).id, "MASTER");

  // Grandmaster: 81-90
  assert.equal(getRankedTier(81).id, "GRANDMASTER");
  assert.equal(getRankedTier(90).id, "GRANDMASTER");

  // Challenger: 91-100
  assert.equal(getRankedTier(91).id, "CHALLENGER");
  assert.equal(getRankedTier(100).id, "CHALLENGER");
});

test("getRankedTier lida com limites e valores decimais/arredondados", () => {
  assert.equal(getRankedTier(-5).id, "IRON");
  assert.equal(getRankedTier(105).id, "CHALLENGER");
  assert.equal(getRankedTier(70.4).id, "EMERALD");
  assert.equal(getRankedTier(70.6).id, "MASTER");
});
