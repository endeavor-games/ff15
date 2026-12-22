/**
 * Fotos dos jogadores. Para acrescentar uma: imagem WebP em public/fotos, registro
 * aqui com o nome em minúsculas e crédito completo. Só entra foto cuja página de
 * origem diz quem é a pessoa.
 */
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

export const PHOTOS: Record<string, Photo> = {
  faker: {
    src: "/fotos/faker.webp",
    ratio: 0.7555,
    x: 0.44,
    y: 0.27,
    zoom: 1.2,
    credit: {
      player: "Faker",
      author: "LLA",
      license: "CC BY 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by/3.0",
      source:
        "https://commons.wikimedia.org/wiki/File:Faker_at_Worlds_2024.jpg",
    },
  },
  chovy: {
    src: "/fotos/chovy.webp",
    ratio: 1,
    x: 0.49,
    y: 0.3,
    zoom: 1.12,
    credit: {
      player: "Chovy",
      author: "E레기",
      license: "CC BY 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by/3.0",
      source:
        "https://commons.wikimedia.org/wiki/File:Chovy_Season_Kickoff_2023.jpg",
    },
  },
  caps: {
    src: "/fotos/caps.webp",
    ratio: 0.86,
    x: 0.51,
    y: 0.31,
    zoom: 1,
    credit: {
      player: "Caps",
      author: "Fomos Esports",
      license: "CC BY 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by/3.0",
      source:
        "https://commons.wikimedia.org/wiki/File:Caps_2025.jpg",
    },
  },
  keria: {
    src: "/fotos/keria.webp",
    ratio: 0.853,
    x: 0.57,
    y: 0.38,
    zoom: 1.12,
    credit: {
      player: "Keria",
      author: "fomos esports",
      license: "CC BY 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by/3.0",
      source:
        "https://commons.wikimedia.org/wiki/File:Keria,_2023_worlds_winning_team_interview.jpg",
    },
  },
};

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
