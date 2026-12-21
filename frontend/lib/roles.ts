import type { Role } from "@/lib/types";

export const ROLES: Role[] = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];

interface RoleInfo {
  label: string;
  /** Desenho do ícone num quadro de 48 x 48; `dim` é a parte apagada. */
  shape: string;
  dim?: string;
  /** Lugar no mapa, em % da largura e da altura. */
  x: number;
  y: number;
}

export const ROLE_INFO: Record<Role, RoleInfo> = {
  TOP: {
    label: "Topo",
    x: 14,
    y: 16,
    shape:
      "M4 4H43L34 13H13V34L4 43Z",
    dim: "M44 20V44H20L27 37H37V27ZM19 19H29V29H19Z",
  },
  JUNGLE: {
    label: "Selva",
    x: 31,
    y: 44,
    shape:
      "M6 1C17 8 23 18 24 29 25 18 31 8 42 1 33 14 27 31 24 47 21 31 15 14 6 1ZM1 16C10 20 18 30 19 43 10 36 4 27 1 16ZM47 16C38 20 30 30 29 43 38 36 44 27 47 16ZM24 4 28.200 12 24 21 19.800 12Z",
  },
  MID: {
    label: "Meio",
    x: 51,
    y: 50,
    shape:
      "M4 44V34L34 4H44V14L14 44Z",
    dim: "M4 25V4H25L18 11H11V18ZM44 23V44H23L30 37H37V30Z",
  },
  ADC: {
    label: "Atirador",
    x: 76,
    y: 82,
    shape:
      "M44 44H5L14 35H35V14L44 5Z",
    dim: "M4 28V4H28L21 11H11V21ZM19 19H29V29H19Z",
  },
  SUPPORT: {
    label: "Suporte",
    x: 88,
    y: 62,
    shape:
      "M17.500 3H30.500L32.500 7 24 16.500 15.500 7ZM0 11H15.500L20.500 16.500 17 28 9 24.500 13 18.500H11C6 18.500 2 14.500 0 11ZM48 11H32.500L27.500 16.500 31 28 39 24.500 35 18.500H37C42 18.500 46 14.500 48 11ZM24 20.500 26.200 22.500 30.500 40.500 24 46 17.500 40.500 21.800 22.500Z",
  },
};
