import test from "node:test";
import assert from "node:assert/strict";
import { displayRating, getRankedTier, RANKED_TIERS } from "../../lib/tiers.ts";
import { pt } from "../../lib/i18n/pt.ts";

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
  assert.equal(pt.tiers[blindNull.id], "Às Cegas");

  const blindUndef = getRankedTier(undefined);
  assert.equal(blindUndef.id, "BLIND");
  assert.equal(pt.tiers[blindUndef.id], "Às Cegas");
});


test("cada elo tem a própria borda, e às cegas usa a neutra", () => {
  assert.equal(getRankedTier(0).frame, 0);
  assert.equal(getRankedTier(95).frame, 8);
  assert.equal(getRankedTier(null).frame, 9);
  const frames = Object.values(RANKED_TIERS).map((t) => t.frame).sort();
  assert.deepEqual(frames, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]);
});

test("displayRating arredonda, limita a 100 e esconde a nota às cegas", () => {
  assert.equal(displayRating(89.6), "90");
  assert.equal(displayRating(102.6), "100");
  assert.equal(displayRating(-3), "0");
  assert.equal(displayRating(null), "?");
});
