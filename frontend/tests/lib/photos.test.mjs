import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { ANONYMOUS, PHOTOS, photoFor } from "../../lib/photos.ts";

test("photoFor acha a foto pelo nome, sem ligar para maiúsculas e espaços", () => {
  assert.equal(photoFor("Faker"), PHOTOS.faker);
  assert.equal(photoFor("faker "), PHOTOS.faker);
});

test("photoFor nunca mostra o rosto de uma pessoa em carta de outra", () => {
  assert.equal(photoFor("Fakerzinho"), ANONYMOUS);
  assert.equal(photoFor(""), ANONYMOUS);
  assert.equal(photoFor("constructor"), ANONYMOUS); // não herda de Object
});

test("toda foto existe em public/ e tem crédito", () => {
  for (const p of [ANONYMOUS, ...Object.values(PHOTOS)]) {
    assert.ok(fs.existsSync("public" + p.src), p.src);
    assert.ok(p.credit.author && p.credit.license && p.credit.licenseUrl && p.credit.source, p.src);
  }
});
