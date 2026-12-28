import { en } from "./en.ts";
import type { Lang } from "./lang.ts";
import { pt, type Dict } from "./pt.ts";

export type { Dict };

export function dict(lang: Lang): Dict {
  return lang === "en" ? en : pt;
}
