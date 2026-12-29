import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { countryCode, FLAGS } from "../../lib/flags.ts";
import { pt } from "../../lib/i18n/pt.ts";

test("os países das cartas atuais têm nome e imagem real da bandeira", () => {
  for (const c of "KR BR CN US FR CA ES PL DK SE CZ BE DE AU NL GR RO BG SI TW".split(" ")) {
    assert.ok(FLAGS.includes(c), c);
    assert.notEqual(pt.draft.fromCountry(2, c), `2 jogadores de ${c}`, c);
    assert.ok(existsSync(new URL(`../../public/flags/${c.toLowerCase()}.svg`, import.meta.url)), c);
  }
});

test("a bandeira vem do arquivo, não de desenho feito à mão", () => {
  const src = readFileSync(new URL("../../components/manager/Flag.tsx", import.meta.url), "utf8");
  assert.match(src, /\/flags\/\$\{code\.toLowerCase\(\)\}\.svg/);
  assert.doesNotMatch(src, /dangerouslySetInnerHTML/);
});

test("countryCode aceita sigla e nome; país desconhecido volta como veio", () => {
  assert.equal(countryCode("KR"), "KR");
  assert.equal(countryCode("South Korea"), "KR");
  assert.equal(countryCode("XX"), "XX");
  assert.equal(countryCode(null), null);
});
