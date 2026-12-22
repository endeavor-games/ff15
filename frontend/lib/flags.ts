/** Nome já com a preposição, para frases como "3 jogadores da Coreia do Sul". A imagem fica em public/flags (flag-icons, MIT). */
export const FLAGS: Record<string, { name: string }> = {
  KR: {
    name: "da Coreia do Sul",
  },
  BR: {
    name: "do Brasil",
  },
  CN: {
    name: "da China",
  },
  US: {
    name: "dos Estados Unidos",
  },
  FR: {
    name: "da França",
  },
  CA: {
    name: "do Canadá",
  },
  ES: {
    name: "da Espanha",
  },
  PL: {
    name: "da Polônia",
  },
  DK: {
    name: "da Dinamarca",
  },
  SE: {
    name: "da Suécia",
  },
  CZ: {
    name: "da Tchéquia",
  },
  BE: {
    name: "da Bélgica",
  },
  DE: {
    name: "da Alemanha",
  },
  AU: {
    name: "da Austrália",
  },
  NL: {
    name: "dos Países Baixos",
  },
  GR: {
    name: "da Grécia",
  },
  RO: {
    name: "da Romênia",
  },
  BG: {
    name: "da Bulgária",
  },
  SI: {
    name: "da Eslovênia",
  },
  TW: {
    name: "de Taiwan",
  },
};

const COUNTRY_CODES: Record<string, string> = {
  "South Korea": "KR",
  Korea: "KR",
  Brazil: "BR",
  China: "CN",
  "United States": "US",
  USA: "US",
  France: "FR",
  Canada: "CA",
  Spain: "ES",
  Poland: "PL",
  Denmark: "DK",
  Sweden: "SE",
  "Czech Republic": "CZ",
  Czechia: "CZ",
  Belgium: "BE",
  Germany: "DE",
  Australia: "AU",
  Netherlands: "NL",
  Greece: "GR",
  Romania: "RO",
  Bulgaria: "BG",
  Slovenia: "SI",
  Taiwan: "TW",
};

export function countryCode(country: string | null | undefined): string | null {
  const c = country?.trim();
  return c ? (COUNTRY_CODES[c] ?? c) : null;
}

export function countryName(code: string): string {
  return FLAGS[code]?.name ?? `de ${code}`;
}
