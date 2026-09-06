import test from "node:test";
import assert from "node:assert/strict";
import { getRankedTier } from "../../lib/tiers.ts";

test("getRankedTier mapeia corretamente os 9 elos por faixa de overall", () => {
  // Ferro: 0-19
  assert.equal(getRankedTier(0).id, "IRON");
  assert.equal(getRankedTier(19).id, "IRON");

  // Bronze: 20-29
  assert.equal(getRankedTier(20).id, "BRONZE");
  assert.equal(getRankedTier(29).id, "BRONZE");

  // Prata: 30-39
  assert.equal(getRankedTier(30).id, "SILVER");
  assert.equal(getRankedTier(39).id, "SILVER");

  // Ouro: 40-49
  assert.equal(getRankedTier(40).id, "GOLD");
  assert.equal(getRankedTier(49).id, "GOLD");

  // Platina: 50-59
  assert.equal(getRankedTier(50).id, "PLATINUM");
  assert.equal(getRankedTier(59).id, "PLATINUM");

  // Esmeralda: 60-69
  assert.equal(getRankedTier(60).id, "EMERALD");
  assert.equal(getRankedTier(69).id, "EMERALD");

  // Mestre: 70-79
  assert.equal(getRankedTier(70).id, "MASTER");
  assert.equal(getRankedTier(79).id, "MASTER");

  // Grandmaster: 80-89
  assert.equal(getRankedTier(80).id, "GRANDMASTER");
  assert.equal(getRankedTier(89).id, "GRANDMASTER");

  // Challenger: 90-100
  assert.equal(getRankedTier(90).id, "CHALLENGER");
  assert.equal(getRankedTier(100).id, "CHALLENGER");
});

test("getRankedTier lida com limites e valores decimais/arredondados", () => {
  assert.equal(getRankedTier(-5).id, "IRON");
  assert.equal(getRankedTier(105).id, "CHALLENGER");
  assert.equal(getRankedTier(69.4).id, "EMERALD");
  assert.equal(getRankedTier(69.6).id, "MASTER");
  assert.equal(getRankedTier(79.4).id, "MASTER");
  assert.equal(getRankedTier(79.6).id, "GRANDMASTER");
  assert.equal(getRankedTier(89.4).id, "GRANDMASTER");
  assert.equal(getRankedTier(89.6).id, "CHALLENGER");
});

test("getRankedTier lida graciosamente com overall nulo ou indefinido (Blind Draft)", () => {
  const blindNull = getRankedTier(null);
  assert.equal(blindNull.id, "BLIND");
  assert.equal(blindNull.label, "Às Cegas");

  const blindUndef = getRankedTier(undefined);
  assert.equal(blindUndef.id, "BLIND");
  assert.equal(blindUndef.label, "Às Cegas");
});

