export type Lang = "pt" | "en";
export const LANGS: Lang[] = ["pt", "en"];
export const LANG_COOKIE = "ff15_lang";

export function isLang(v: string | undefined): v is Lang {
  return LANGS.includes(v as Lang);
}

/** Caminho sem o idioma: "/pt/manager", "/en/manager" e "/manager" viram "/manager". */
export function barePath(pathname: string): string {
  return pathname.replace(/^\/(pt|en)(?=\/|$)/, "") || "/";
}

const isAdmin = (path: string) => /^\/admin(\/|$)/.test(path);

/** Caminho público: pt sem prefixo, en com "/en"; "/admin" nunca ganha prefixo. */
export function localPath(path: string, lang: Lang): string {
  if (lang === "pt" || isAdmin(path)) return path;
  return path === "/" ? "/en" : `/en${path}`;
}

function browserLang(accept: string | null): Lang {
  const tags = (accept ?? "")
    .split(",")
    .map((part) => {
      const [tag, ...params] = part.trim().toLowerCase().split(";");
      const q = params.map((p) => p.trim()).find((p) => p.startsWith("q="));
      return { tag: tag.trim(), q: q ? Number(q.slice(2)) : 1 };
    })
    .filter(({ tag, q }) => tag && tag !== "*" && q > 0)
    .sort((a, b) => b.q - a.q)
    .map(({ tag }) => tag);
  const known = tags.find((tag) => /^(pt|en)/.test(tag));
  if (known) return known.startsWith("pt") ? "pt" : "en";
  return tags.length ? "en" : "pt";
}

export type Decision = { kind: "next" } | { kind: "rewrite" | "redirect"; path: string };

export function decide(req: { pathname: string; cookie?: string; accept: string | null; auto: boolean }): Decision {
  const { pathname, cookie, accept, auto } = req;
  const bare = barePath(pathname);
  if (bare !== pathname) {
    // "/en/..." já diz o idioma; "/pt/..." é endereço interno e volta para o público.
    return pathname.split("/")[1] === "en" && !isAdmin(bare) ? { kind: "next" } : { kind: "redirect", path: bare };
  }
  const lang = isAdmin(bare) ? "pt" : isLang(cookie) ? cookie : auto ? browserLang(accept) : "pt";
  if (lang === "en") return { kind: "redirect", path: localPath(bare, "en") };
  return { kind: "rewrite", path: bare === "/" ? "/pt" : `/pt${bare}` };
}
