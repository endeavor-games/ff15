import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { LOGOS, logoFor } from "../../lib/logos.ts";

test("logoFor acha o logo pelo nome como as telas mostram", () => {
  const [key, logo] = Object.entries(LOGOS)[0];
  assert.equal(logoFor(key.toUpperCase()), logo);
  assert.equal(logoFor(`${key}, LCK 2024`), logo);
  assert.equal(logoFor("Seu time"), null);
  assert.equal(logoFor("constructor"), null); // não herda de Object
});

test("todo logo existe em public/ e tem crédito", () => {
  assert.ok(Object.keys(LOGOS).length > 0);
  for (const l of Object.values(LOGOS)) {
    assert.ok(fs.existsSync("public" + l.src), l.src);
    assert.ok(l.credit.author && l.credit.license && l.credit.licenseUrl && l.credit.source, l.src);
  }
});
