import type { Role } from "@/lib/types";

export const ROLES: Role[] = ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"];

interface RoleInfo {
  label: string;
  /** Ícone de posição do cliente do LoL (34 x 34, via Community Dragon); `dim` é a parte apagada. */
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
      "M4 4 4.003 28.045 9 23 9 9 23 9 28.045 4.003Z",
    dim: "M21,14H14v7h7V14Zm5-3V26L11.014,26l-4,4H30V7.016Z",
  },
  JUNGLE: {
    label: "Selva",
    x: 31,
    y: 44,
    shape:
      "M25,3c-2.128,3.3-5.147,6.851-6.966,11.469A42.373,42.373,0,0,1,20,20a27.7,27.7,0,0,1,1-3C21,12.023,22.856,8.277,25,3ZM13,20c-1.488-4.487-4.76-6.966-9-9,3.868,3.136,4.422,7.52,5,12l3.743,3.312C14.215,27.917,16.527,30.451,17,31c4.555-9.445-3.366-20.8-8-28C11.67,9.573,13.717,13.342,13,20Zm8,5a15.271,15.271,0,0,1,0,2l4-4c0.578-4.48,1.132-8.864,5-12C24.712,13.537,22.134,18.854,21,25Z",
  },
  MID: {
    label: "Meio",
    x: 51,
    y: 50,
    shape:
      "M25 4 4 25 4 30 9 30 30 9 30 4Z",
    dim: "M30,12.968l-4.008,4L26,26H17l-4,4H30ZM16.979,8L21,4H4V20.977L8,17,8,8h8.981Z",
  },
  ADC: {
    label: "Atirador",
    x: 76,
    y: 82,
    shape:
      "M29.997 5.955 25 11 25 25 11 25 5.955 29.997 30 30Z",
    dim: "M13,20h7V13H13v7ZM4,4V26.984l3.955-4L8,8,22.986,8l4-4H4Z",
  },
  SUPPORT: {
    label: "Suporte",
    x: 88,
    y: 62,
    shape:
      "M26,13c3.535,0,8-4,8-4H23l-3,3,2,7,5-2-3-4h2ZM22,5L20.827,3H13.062L12,5l5,6Zm-5,9-1-1L13,28l4,3,4-3L18,13ZM11,9H0s4.465,4,8,4h2L7,17l5,2,2-7Z",
  },
};
