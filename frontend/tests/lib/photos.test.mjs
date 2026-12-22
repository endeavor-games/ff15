import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { ANONYMOUS, PHOTOS, photoBox, photoFor } from "../../lib/photos.ts";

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

test("photoBox mede largura e altura pela altura da moldura, então a foto nunca estica", () => {
  // A moldura da carta não tem 2:3 (inset -1.6% 5%): medir a largura em % dela esticava a foto.
  for (const p of [ANONYMOUS, ...Object.values(PHOTOS)]) {
    const box = photoBox(p, 100, 62, 33);
    const [w, h] = [box.width, box.height].map((v) => v.match(/^([\d.]+)cqh$/));
    assert.ok(w && h, `${p.src}: ${box.width} x ${box.height}`);
    assert.ok(Math.abs(Number(w[1]) / Number(h[1]) - p.ratio) < 1e-9, p.src);
  }
});
