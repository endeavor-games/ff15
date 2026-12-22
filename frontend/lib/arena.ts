/**
 * O mapa e tudo que se posiciona nele, em % da largura e da altura.
 * A imagem é da Riot: para trocar por um mapa próprio, basta mudar este arquivo.
 */
import type { Role } from "@/lib/types";
import type { SideId } from "./live.ts";

export type Point = [number, number];

export const MAP_SRC = "/img/rift.webp";

export const BASE: Record<SideId, Point> = { a: [9, 90], b: [91, 9] };
export const NEXUS: Record<SideId, Point> = { a: [10.5, 88.5], b: [89.5, 10.8] };
export const BARON: Point = [33, 29.5];
export const DRAGON: Point = [67, 70.3];

/** Torres de cada lado por rota, da mais externa à da base. */
export const TOWERS: Record<SideId, Record<"top" | "mid" | "bot", Point[]>> = {
  a: {
    top: [[6.7, 29.5], [10, 55], [7.8, 71]],
    mid: [[39.4, 57], [34, 67.5], [24.6, 75]],
    bot: [[71, 92.3], [46.6, 90], [29, 91.5]],
  },
  b: {
    top: [[29, 6.7], [53.5, 9.7], [70.6, 8]],
    mid: [[60.3, 42.6], [65.9, 32], [75.1, 24.5]],
    bot: [[93.4, 69.6], [90, 44.5], [92, 29]],
  },
};

/** Inibidor de cada rota, atrás da torre da base. */
export const INHIBITORS: Record<SideId, Record<"top" | "mid" | "bot", Point>> = {
  a: { top: [8, 75.5], mid: [21.8, 78.3], bot: [23.3, 91.8] },
  b: { top: [76, 8], mid: [78.5, 21.5], bot: [91.8, 23.5] },
};

/** As duas torres que protegem o Nexus. */
export const NEXUS_TOWERS: Record<SideId, [Point, Point]> = {
  a: [[11.8, 84], [14.8, 87.3]],
  b: [[84.8, 12], [88, 16]],
};

/** Caminho das tropas, da base azul à vermelha. */
export const LANE_PATHS: Point[][] = [
  [[9, 76], [8, 30], [10, 13], [30, 7], [76, 8]],
  [[25, 75], [50, 50], [75, 25]],
  [[24, 92], [70, 93], [88, 88], [93, 70], [92, 24]],
];

/** O rio, do topo à rota de baixo. */
export const RIVER: Point[] = [
  [18, 19], [25, 29], [33, 36], [42, 43], [50, 50], [58, 57], [66, 63], [75, 69], [81, 79],
];

/** Onde cada um fica quando não há lance. */
export const HOME: Record<SideId, Record<Role, Point>> = {
  a: { TOP: [10, 20], JUNGLE: [27, 51], MID: [44, 56], ADC: [75, 91], SUPPORT: [82, 86] },
  b: { TOP: [18, 9], JUNGLE: [63, 34], MID: [55, 45], ADC: [92, 75], SUPPORT: [88, 81] },
};

/** A volta do caçador pela selva, passando pelo rio. */
export const JUNGLE_ROUTE: Record<SideId, Point[]> = {
  a: [[24, 55], [33, 38], [47, 73], [63, 62]],
  b: [[75, 44], [64, 59], [48, 26], [36, 35]],
};

/** Onde acontecem as lutas de cada lugar. */
export const PLACES: Record<"top" | "mid" | "bot" | "river" | "base", Point> = {
  top: [13, 14],
  mid: [50, 50],
  bot: [84, 85],
  river: [60, 62],
  base: [30, 69],
};
