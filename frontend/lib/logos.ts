/**
 * Logos dos times, do Leaguepedia. Gerados por `python -m scripts.etl_leaguepedia_images`
 * (WebP em public/logos e uma linha em logos.data.ts, com o crédito).
 */
import { LOGOS } from "./logos.data.ts";

export interface Logo {
  src: string;
  /** Largura dividida pela altura. */
  ratio: number;
  /** Logo quase preto: aparece sobre um fundo claro. */
  dark?: boolean;
  credit: { team: string; author: string; license: string; licenseUrl: string; source: string };
}

export { LOGOS };

/** Aceita o nome como as telas mostram: "T1" ou "T1, LCK 2024". Sem logo, null. */
export function logoFor(name: string): Logo | null {
  const key = name.split(", ")[0].trim().toLowerCase();
  return Object.hasOwn(LOGOS, key) ? LOGOS[key] : null;
}
