import test from "node:test";
import assert from "node:assert/strict";
import { barePath, decide, localPath } from "../../lib/i18n/lang.ts";

const go = (pathname, extra = {}) => decide({ pathname, accept: null, auto: true, ...extra });
const en = { kind: "redirect", path: "/en/manager" };
const pt = { kind: "rewrite", path: "/pt/manager" };

test("tabela de escolha do idioma", () => {
  assert.deepEqual(go("/en/manager", { cookie: "pt", accept: "pt-BR" }), { kind: "next" });
  assert.deepEqual(go("/manager", { cookie: "en", accept: "pt-BR" }), en);
  assert.deepEqual(go("/manager", { cookie: "pt", accept: "en-US" }), pt);
  assert.deepEqual(go("/manager", { accept: "pt-PT,en;q=0.8" }), pt);
  assert.deepEqual(go("/manager", { accept: "en-US,en;q=0.9,pt;q=0.8" }), en);
  assert.deepEqual(go("/manager", { accept: "es-MX,es;q=0.9" }), en);
  assert.deepEqual(go("/manager", { accept: "es,pt;q=0.5" }), pt);
  assert.deepEqual(go("/manager", { accept: "en;q=0.5, pt;q=0.9" }), pt);
  for (const accept of [null, "", "*"]) assert.deepEqual(go("/manager", { accept }), pt);
  assert.deepEqual(go("/manager", { cookie: "xx", accept: "en" }), en);
});
test("com o automático desligado, só a escolha salva leva ao inglês", () => {
  assert.deepEqual(go("/manager", { accept: "en-US", auto: false }), pt);
  assert.deepEqual(go("/manager", { cookie: "en", auto: false }), en);
});
test("início, admin e prefixos", () => {
  assert.deepEqual(go("/"), { kind: "rewrite", path: "/pt" });
  assert.deepEqual(go("/", { cookie: "en" }), { kind: "redirect", path: "/en" });
  assert.deepEqual(go("/admin", { cookie: "en", accept: "en" }), { kind: "rewrite", path: "/pt/admin" });
  assert.deepEqual(go("/en/admin"), { kind: "redirect", path: "/admin" });
  assert.deepEqual(go("/pt/manager"), { kind: "redirect", path: "/manager" });
  assert.deepEqual(go("/ensaio"), { kind: "rewrite", path: "/pt/ensaio" });
});
test("caminhos: o mesmo resultado para o endereço público e o interno", () => {
  for (const p of ["/pt/manager", "/en/manager", "/manager"]) assert.equal(barePath(p), "/manager");
  for (const p of ["/pt", "/en", "/"]) assert.equal(barePath(p), "/");
  assert.equal(barePath("/ensaio"), "/ensaio");
  assert.equal(localPath("/", "en"), "/en");
  assert.equal(localPath("/manager", "en"), "/en/manager");
  assert.equal(localPath("/manager", "pt"), "/manager");
  assert.equal(localPath("/admin", "en"), "/admin");
});
