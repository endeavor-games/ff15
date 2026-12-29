import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { en } from "../../lib/i18n/en.ts";
import { pt } from "../../lib/i18n/pt.ts";
import { dict } from "../../lib/i18n/index.ts";
import { LOGOS } from "../../lib/logos.ts";
import { ANONYMOUS, PHOTOS } from "../../lib/photos.ts";

// Folhas do dicionário como [caminho, texto]; função recebe 2 em cada parâmetro.
const leaves = (d, path = "") =>
  Object.entries(d).flatMap(([key, v]) => {
    const k = path ? `${path}.${key}` : key;
    if (typeof v === "function") return [[k, v(...Array(v.length).fill(2))]];
    return typeof v === "object" ? leaves(v, k) : [[k, v]];
  });

const ALLOWED = new Set(["footer.otherLanguage"]);

test("cada idioma tem o seu dicionário", () => {
  assert.equal(dict("pt"), pt);
  assert.equal(dict("en"), en);
  assert.deepEqual([pt.locale, en.locale], ["pt-BR", "en-US"]);
});

test("o inglês tem as mesmas chaves e nenhuma vazia", () => {
  assert.deepEqual(leaves(en).map(([k]) => k), leaves(pt).map(([k]) => k));
  for (const [k, v] of leaves(en)) assert.notEqual(v, "", k);
});

test("o dicionário inglês não tem português", () => {
  const PT = /[ãõçáéíóúâêô]|\b(não|você|seu|sua|time|jogar|partida|rodada|com|para|uma|dos|das)\b/i;
  for (const [k, v] of leaves(en)) if (!ALLOWED.has(k)) assert.doesNotMatch(v, PT, k);
});

// Iguais nos dois idiomas de propósito: nomes e palavras que o português também usa.
const SAME = new Set(["site.title", "nav.menu", "nav.manager", "footer.admin", "tiers.BRONZE", "lobby.normal", "bracket.final"]);

test("nenhum texto inglês ficou igual ao português", () => {
  const original = new Map(leaves(pt));
  const same = leaves(en).filter(([k, v]) => v === original.get(k) && !SAME.has(k));
  assert.deepEqual(same.map(([k]) => k), []);
});

test("frases em inglês do Mundial e do fim de jogo", () => {
  const w = en.worlds;
  assert.deepEqual(
    [w.youAreChampion, w.playQuarters, w.playSemis, w.playFinal, en.match.summary("T1", 30, 12, 8)],
    ["You are the world champion", "Play the quarterfinals", "Play the semifinal", "Play the final",
      "T1 won in 30 min, kills 12\u00a0to\u00a08"],
  );
});

test("os textos fixos de autor e licença têm tradução", () => {
  const fixed = [...Object.values(PHOTOS), ...Object.values(LOGOS), ANONYMOUS]
    .flatMap(({ credit }) => [credit.author, credit.license])
    .filter((s) => /[à-ÿ]|direitos/i.test(s));
  assert.ok(fixed.length > 0);
  for (const s of new Set(fixed)) assert.ok(Object.hasOwn(en.credits.terms, s), s);
  // A chave é o próprio texto do arquivo gerado.
  for (const [k, v] of Object.entries(pt.credits.terms)) assert.equal(v, k);
});

test("o placar da série sai do dicionário em todas as telas", () => {
  assert.deepEqual([pt.match.score(2, 1), en.match.score(2, 1)], ["2 x 1", "2-1"]);
  assert.deepEqual([pt.match.versus, en.match.versus], ["x", "vs"]);
  for (const f of ["components/MatchResult.tsx", "components/manager/TournamentScreen.tsx", "components/live/LiveMatch.tsx"]) {
    const src = fs.readFileSync(f, "utf-8");
    assert.match(src, /\.match\.score\(/, f);
    assert.doesNotMatch(src, /\} x [${]|: "x"/, f);
  }
});

test("o seletor recarrega a página, salva a escolha e mantém a query", () => {
  const src = fs.readFileSync("components/LanguageLink.tsx", "utf-8");
  assert.match(src, /<a\b/);
  assert.doesNotMatch(src, /next\/link|LocalLink/);
  assert.ok(src.includes("`${LANG_COOKIE}=${other}; Max-Age=31536000; Path=/; SameSite=Lax`"));
  assert.match(src, /location\.search \+ location\.hash/);
  // O clique do meio abre em outra aba e não dispara onClick.
  assert.match(src, /onAuxClick/);
  assert.match(fs.readFileSync("components/Footer.tsx", "utf-8"), /<LanguageLink\b/);
});

test("ninguém usa next/link direto", () => {
  const found = ["app", "components", "content"]
    .filter((dir) => fs.existsSync(dir))
    .flatMap((dir) => fs.readdirSync(dir, { recursive: true }).map((f) => `${dir}/${f}`.replaceAll("\\", "/")))
    .filter((f) => f.endsWith(".tsx") && f !== "components/I18n.tsx")
    .filter((f) => /["']next\/link["']/.test(fs.readFileSync(f, "utf-8")));
  assert.deepEqual(found, []);
});
