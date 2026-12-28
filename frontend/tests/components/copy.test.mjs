import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

// A marca lateral da linha do usuário (inset 2px) não é brilho.
const BANNED =
  /OVR|•|→|&rarr;|←|&larr;|Suíça|344|50 a 99|100%\s+\p{L}|shadow-\[(?!inset_2px_0_)|lol-btn|lol-frame|lol-corner|\p{Extended_Pictographic}/u;

const files = (dir) =>
  fs.readdirSync(dir, { recursive: true }).map((f) => `${dir}/${f}`.replaceAll("\\", "/"));
const read = (f) => fs.readFileSync(f, "utf-8");

test("as telas não voltam a ter selos, setas, brilho, emoji nem frases antigas", () => {
  const found = ["app", "components", "content", "lib/i18n"]
    .flatMap(files)
    .filter((f) => /\.(tsx?|css)$/.test(f) && !f.includes("/admin/"))
    .flatMap((f) =>
      fs
        .readFileSync(f, "utf-8")
        .split("\n")
        .flatMap((line, i) => (BANNED.test(line) ? [`${f}:${i + 1} ${line.match(BANNED)[0]}`] : [])),
    );
  assert.deepEqual(found, []);
});

test("o texto não diz que as estatísticas são estimadas", () => {
  const found = ["app", "content"]
    .flatMap(files)
    .filter((f) => f.endsWith(".tsx"))
    .filter((f) => (f.startsWith("content/en/") ? /estimated|estimad/i : /estimad/i).test(read(f)));
  assert.deepEqual(found, []);
});

test("cada página de texto existe nos dois idiomas, com título", () => {
  const pages = (lang) => fs.readdirSync(`content/${lang}`).sort();
  assert.equal(pages("pt").length, 6);
  assert.deepEqual(pages("en"), pages("pt"));
  for (const f of files("content").filter((f) => f.endsWith(".tsx"))) assert.match(read(f), /export const title = "/, f);
});

test("as páginas em inglês não têm português e mantêm as âncoras", () => {
  const ids = (f) => [...read(f).matchAll(/\bid="([^"]+)"/g)].map((m) => m[1]);
  for (const page of fs.readdirSync("content/en")) {
    assert.doesNotMatch(read(`content/en/${page}`), /[ãõçáéíóúâêô]|(?<!\.)\b(não|você|com|para|uma|dos|das)\b/i, page);
    assert.deepEqual(ids(`content/en/${page}`), ids(`content/pt/${page}`), page);
  }
});

test("a Privacidade cita o cookie do idioma e os textos legais dizem qual versão vale", () => {
  for (const lang of ["pt", "en"]) assert.match(read(`content/${lang}/privacidade.tsx`), /ff15_lang/);
  for (const page of ["termos", "privacidade"]) {
    assert.match(read(`content/pt/${page}.tsx`), /se as versões divergirem, vale a em\s+português/);
    assert.match(read(`content/en/${page}.tsx`), /if the versions differ, the\s+Portuguese one prevails/);
  }
});

test("o Tailwind lê as páginas de texto", () => {
  assert.match(read("tailwind.config.ts"), /"\.\/content\/\*\*\/\*\.\{ts,tsx\}"/);
});
