import test from "node:test";
import assert from "node:assert/strict";
import { readEffects, saveEffects } from "../../lib/effects.ts";

const memory = () => {
  const data = new Map();
  return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => data.set(k, v) };
};

test("sem escolha salva, vale a preferência do sistema", () => {
  assert.equal(readEffects(memory(), true), false);
  assert.equal(readEffects(memory(), false), true);
});

test("a escolha salva vale mais que a do sistema", () => {
  const storage = memory();
  saveEffects(storage, true);
  assert.equal(readEffects(storage, true), true);
  saveEffects(storage, false);
  assert.equal(readEffects(storage, false), false);
});

test("armazenamento bloqueado não quebra nada", () => {
  const blocked = { getItem: () => { throw new Error("bloqueado"); }, setItem: () => { throw new Error("bloqueado"); } };
  assert.equal(readEffects(blocked, true), false);
  assert.doesNotThrow(() => saveEffects(blocked, true));
  assert.equal(readEffects(null, false), true);
});

test("salvar avisa as outras telas", () => {
  const types = [];
  globalThis.window = { dispatchEvent: (e) => types.push(e.type) };
  try {
    saveEffects(memory(), true);
  } finally {
    delete globalThis.window;
  }
  assert.deepEqual(types, ["ff15-effects"]);
});
