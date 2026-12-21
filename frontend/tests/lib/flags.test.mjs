import test from "node:test";
import assert from "node:assert/strict";
import { countryCode, FLAGS, getCountryFlag } from "../../lib/flags.ts";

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

test("os países das cartas atuais têm bandeira e nome", () => {
  for (const c of "KR BR CN US FR CA ES PL DK SE CZ BE DE AU NL GR RO BG SI TW".split(" "))
    assert.ok(FLAGS[c]?.svg && FLAGS[c]?.name, c);
});

test("countryCode aceita sigla e nome; país desconhecido volta como veio", () => {
  assert.equal(countryCode("KR"), "KR");
  assert.equal(countryCode("South Korea"), "KR");
  assert.equal(countryCode("XX"), "XX");
  assert.equal(countryCode(null), null);
});
