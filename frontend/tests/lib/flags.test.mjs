import test from "node:test";
import assert from "node:assert/strict";
import { getCountryFlag } from "../../lib/flags.ts";

test("getCountryFlag mapeia países e códigos para emojis", () => {
  assert.equal(getCountryFlag("South Korea"), "🇰🇷");
  assert.equal(getCountryFlag("KR"), "🇰🇷");
  assert.equal(getCountryFlag("Brazil"), "🇧🇷");
  assert.equal(getCountryFlag("BR"), "🇧🇷");
  assert.equal(getCountryFlag("China"), "🇨🇳");
  assert.equal(getCountryFlag("CN"), "🇨🇳");
  assert.equal(getCountryFlag("United States"), "🇺🇸");
  assert.equal(getCountryFlag("US"), "🇺🇸");
});

test("getCountryFlag lida com nulo ou desconhecido", () => {
  assert.equal(getCountryFlag(null), "🌐");
  assert.equal(getCountryFlag(undefined), "🌐");
  assert.equal(getCountryFlag("Atlantis"), "🌐");
});
