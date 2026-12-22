import test from "node:test";
import assert from "node:assert/strict";
import { countryCode, FLAGS } from "../../lib/flags.ts";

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
