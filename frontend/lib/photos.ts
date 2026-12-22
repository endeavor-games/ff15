/**
 * Fotos dos jogadores, do Leaguepedia (a mesma base do LoLdle). Geradas por
 * `python -m scripts.etl_leaguepedia_images`: WebP em public/fotos e uma linha em
 * photos.data.ts com o crédito. Só entra foto cuja página de origem diz quem é a pessoa.
 */
import { LEAGUEPEDIA_PHOTOS } from "./photos.data.ts";

export interface Photo {
  src: string;
  /** Largura dividida pela altura. */
  ratio: number;
  /** Centro do rosto, de 0 a 1. */
  x: number;
  y: number;
  zoom: number;
  credit: {
    player: string;
    author: string;
    license: string;
    licenseUrl: string;
    source: string;
  };
}

export const ANONYMOUS: Photo = {
  src: "/fotos/anonimo.webp",
  ratio: 0.6667,
  x: 0.515,
  y: 0.262,
  zoom: 2.35,
  credit: {
    player: "Jogador sem foto",
    author: "Sander van der Wel from Netherlands",
    license: "CC BY-SA 2.0",
    licenseUrl: "https://creativecommons.org/licenses/by-sa/2.0",
    source:
      "https://commons.wikimedia.org/wiki/File:(13-365)_Hey!..._You_gotta_the_money%3F%3F_(5182418375).jpg",
  },
};

/** Fotos do Leaguepedia, uma linha por jogador em photos.data.ts. */
export const PHOTOS: Record<string, Photo> = LEAGUEPEDIA_PHOTOS;

/**
 * Tamanho e posição da foto numa moldura com `container-type: size`. Largura e altura
 * vêm da altura da moldura (cqh), então a foto não estica em moldura de nenhuma proporção.
 * `zoom` é a altura em % da moldura; `x`/`y`, onde o rosto deve cair, em %.
 */
export function photoBox(photo: Photo, zoom: number, x: number, y: number) {
  const h = photo.zoom * zoom;
  const w = h * photo.ratio;
  // Sem passar da borda: entre 100% - tamanho e 0.
  return {
    width: `${w}cqh`,
    height: `${h}cqh`,
    left: `clamp(calc(100cqw - ${w}cqh), calc(${x}cqw - ${photo.x * w}cqh), 0px)`,
    top: `clamp(calc(100cqh - ${h}cqh), calc(${y}cqh - ${photo.y * h}cqh), 0px)`,
  };
}

export function photoFor(handle: string): Photo {
  const key = handle.trim().toLowerCase();
  return Object.hasOwn(PHOTOS, key) ? PHOTOS[key] : ANONYMOUS;
}
