const COUNTRY_FLAGS: Record<string, string> = {
  // Ásia / LCK / LPL / PCS
  KR: "🇰🇷",
  "South Korea": "🇰🇷",
  Korea: "🇰🇷",
  CN: "🇨🇳",
  China: "🇨🇳",
  TW: "🇹🇼",
  Taiwan: "🇹🇼",
  HK: "🇭🇰",
  "Hong Kong": "🇭🇰",
  JP: "🇯🇵",
  Japan: "🇯🇵",
  VN: "🇻🇳",
  Vietnam: "🇻🇳",

  // Américas / LCS / CBLOL / LLA
  BR: "🇧🇷",
  Brazil: "🇧🇷",
  US: "🇺🇸",
  USA: "🇺🇸",
  "United States": "🇺🇸",
  CA: "🇨🇦",
  Canada: "🇨🇦",
  AR: "🇦🇷",
  Argentina: "🇦🇷",
  CL: "🇨🇱",
  Chile: "🇨🇱",
  MX: "🇲🇽",
  Mexico: "🇲🇽",

  // Europa / LEC
  DK: "🇩🇰",
  Denmark: "🇩🇰",
  DE: "🇩🇪",
  Germany: "🇩🇪",
  FR: "🇫🇷",
  France: "🇫🇷",
  ES: "🇪🇸",
  Spain: "🇪🇸",
  SE: "🇸🇪",
  Sweden: "🇸🇪",
  PL: "🇵🇱",
  Poland: "🇵🇱",
  GB: "🇬🇧",
  UK: "🇬🇧",
  "United Kingdom": "🇬🇧",
  TR: "🇹🇷",
  Turkey: "🇹🇷",
  AU: "🇦🇺",
  Australia: "🇦🇺",
  HR: "🇭🇷",
  Croatia: "🇭🇷",
  BG: "🇧🇬",
  Bulgaria: "🇧🇬",
  CZ: "🇨🇿",
  "Czech Republic": "🇨🇿",
  Czechia: "🇨🇿",
  BE: "🇧🇪",
  Belgium: "🇧🇪",
  GR: "🇬🇷",
  Greece: "🇬🇷",
  RO: "🇷🇴",
  Romania: "🇷🇴",
  NL: "🇳🇱",
  Netherlands: "🇳🇱",
  SI: "🇸🇮",
  Slovenia: "🇸🇮",
  NO: "🇳🇴",
  Norway: "🇳🇴",
  FI: "🇫🇮",
  Finland: "🇫🇮",
  IT: "🇮🇹",
  Italy: "🇮🇹",
  PT: "🇵🇹",
  Portugal: "🇵🇹",
};

export function getCountryFlag(country: string | null | undefined): string {
  if (!country) return "🌐";
  const trimmed = country.trim();
  return COUNTRY_FLAGS[trimmed] || "🌐";
}

/** Nome já com a preposição, para frases como "3 jogadores da Coreia do Sul". Desenho em 30 x 20. */
export const FLAGS: Record<string, { name: string; svg: string }> = {
  KR: {
    name: "da Coreia do Sul",
    svg: '<path d="M0 0H30V20H0Z" fill="#fff"/><path d="M10 10A5 5 0 0 1 20 10Z" fill="#cd2e3a"/><path d="M10 10A5 5 0 0 0 20 10Z" fill="#0047a0"/><path d="M4 4 7 2 8 4 5 6ZM22 4 23 2 26 4 25 6ZM4 16 5 14 8 16 7 18ZM22 16 25 14 26 16 23 18Z" fill="#222"/>',
  },
  BR: {
    name: "do Brasil",
    svg: '<path d="M0 0H30V20H0Z" fill="#169b48"/><path d="M15 2 27 10 15 18 3 10Z" fill="#fedd00"/><circle cx="15" cy="10" r="4" fill="#1b2a7a"/>',
  },
  CN: {
    name: "da China",
    svg: '<path d="M0 0H30V20H0Z" fill="#de2910"/><path d="M7 3 8.2 6.5H12L9 8.8 10.1 12.3 7 10.2 3.9 12.3 5 8.8 2 6.5H5.8Z" fill="#ffde00"/>',
  },
  US: {
    name: "dos Estados Unidos",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#b22234"/><path d="M0 2.86H30V20H0Z" fill="#fff"/><path d="M0 5.71H30V20H0Z" fill="#b22234"/><path d="M0 8.57H30V20H0Z" fill="#fff"/><path d="M0 11.43H30V20H0Z" fill="#b22234"/><path d="M0 14.29H30V20H0Z" fill="#fff"/><path d="M0 17.14H30V20H0Z" fill="#b22234"/><path d="M0 0H13V11.4H0Z" fill="#3c3b6e"/><path d="M2 2H4V4H2ZM6 2H8V4H6ZM10 2H12V4H10ZM4 5H6V7H4ZM8 5H10V7H8ZM2 8H4V10H2ZM6 8H8V10H6ZM10 8H12V10H10Z" fill="#fff"/>',
  },
  FR: {
    name: "da França",
    svg: '<path d="M0.0 0H30V20H0.0Z" fill="#1c3f94"/><path d="M10.0 0H30V20H10.0Z" fill="#fff"/><path d="M20.0 0H30V20H20.0Z" fill="#ed2939"/>',
  },
  CA: {
    name: "do Canadá",
    svg: '<path d="M0 0H30V20H0Z" fill="#fff"/><path d="M0 0H7.5V20H0ZM22.5 0H30V20H22.5Z" fill="#d52b1e"/><path d="M15 3 16.4 5.7 18 5 17.4 8.6 19.2 7.2 19.8 8.4 21.6 8 20.8 10.4 21.6 11 18 13.8 18.4 15 15.4 14.5V17H14.6V14.5L11.6 15 12 13.8 8.4 11 9.2 10.4 8.4 8 10.2 8.4 10.8 7.2 12.6 8.6 12 5 13.6 5.7Z" fill="#d52b1e"/>',
  },
  ES: {
    name: "da Espanha",
    svg: '<path d="M0 0H30V20H0Z" fill="#aa151b"/><path d="M0 5H30V15H0Z" fill="#f1bf00"/><path d="M7 7.5H11V11A2 2 0 0 1 7 11Z" fill="#aa151b"/>',
  },
  PL: {
    name: "da Polônia",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#fff"/><path d="M0 10.0H30V20H0Z" fill="#dc143c"/>',
  },
  DK: {
    name: "da Dinamarca",
    svg: '<path d="M0 0H30V20H0Z" fill="#c8102e"/><path d="M9 0H13V8H30V12H13V20H9V12H0V8H9Z" fill="#fff"/>',
  },
  SE: {
    name: "da Suécia",
    svg: '<path d="M0 0H30V20H0Z" fill="#006aa7"/><path d="M9 0H13V8H30V12H13V20H9V12H0V8H9Z" fill="#fecc02"/>',
  },
  CZ: {
    name: "da Tchéquia",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#fff"/><path d="M0 10.0H30V20H0Z" fill="#d7141a"/><path d="M0 0 15 10 0 20Z" fill="#11457e"/>',
  },
  BE: {
    name: "da Bélgica",
    svg: '<path d="M0.0 0H30V20H0.0Z" fill="#111"/><path d="M10.0 0H30V20H10.0Z" fill="#fdda24"/><path d="M20.0 0H30V20H20.0Z" fill="#ef3340"/>',
  },
  DE: {
    name: "da Alemanha",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#111"/><path d="M0 6.67H30V20H0Z" fill="#d00"/><path d="M0 13.33H30V20H0Z" fill="#ffce00"/>',
  },
  AU: {
    name: "da Austrália",
    svg: '<path d="M0 0H30V20H0Z" fill="#012169"/><g transform="scale(0.5 0.5)"><path d="M0 0H30V20H0Z" fill="#012169"/><path d="M0 0 30 20M30 0 0 20" stroke="#fff" stroke-width="4"/><path d="M0 0 30 20M30 0 0 20" stroke="#c8102e" stroke-width="1.4"/><path d="M15 0V20M0 10H30" stroke="#fff" stroke-width="6.6"/><path d="M15 0V20M0 10H30" stroke="#c8102e" stroke-width="4"/></g><path d="M7.50 12.40 8.11 14.16 9.97 14.20 8.49 15.32 9.03 17.10 7.50 16.04 5.97 17.10 6.51 15.32 5.03 14.20 6.89 14.16Z" fill="#fff"/><path d="M22.50 2.60 22.83 3.55 23.83 3.57 23.03 4.17 23.32 5.13 22.50 4.56 21.68 5.13 21.97 4.17 21.17 3.57 22.17 3.55Z" fill="#fff"/><path d="M19.00 7.60 19.33 8.55 20.33 8.57 19.53 9.17 19.82 10.13 19.00 9.56 18.18 10.13 18.47 9.17 17.67 8.57 18.67 8.55Z" fill="#fff"/><path d="M26.00 6.60 26.33 7.55 27.33 7.57 26.53 8.17 26.82 9.13 26.00 8.56 25.18 9.13 25.47 8.17 24.67 7.57 25.67 7.55Z" fill="#fff"/><path d="M22.50 14.40 22.88 15.48 24.02 15.51 23.11 16.20 23.44 17.29 22.50 16.64 21.56 17.29 21.89 16.20 20.98 15.51 22.12 15.48Z" fill="#fff"/>',
  },
  NL: {
    name: "dos Países Baixos",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#ae1c28"/><path d="M0 6.67H30V20H0Z" fill="#fff"/><path d="M0 13.33H30V20H0Z" fill="#21468b"/>',
  },
  GR: {
    name: "da Grécia",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#0d5eaf"/><path d="M0 2.22H30V20H0Z" fill="#fff"/><path d="M0 4.44H30V20H0Z" fill="#0d5eaf"/><path d="M0 6.67H30V20H0Z" fill="#fff"/><path d="M0 8.89H30V20H0Z" fill="#0d5eaf"/><path d="M0 11.11H30V20H0Z" fill="#fff"/><path d="M0 13.33H30V20H0Z" fill="#0d5eaf"/><path d="M0 15.56H30V20H0Z" fill="#fff"/><path d="M0 17.78H30V20H0Z" fill="#0d5eaf"/><path d="M0 0H11.1V11.1H0Z" fill="#0d5eaf"/><path d="M4.4 0H6.7V4.4H11.1V6.7H6.7V11.1H4.4V6.7H0V4.4H4.4Z" fill="#fff"/>',
  },
  RO: {
    name: "da Romênia",
    svg: '<path d="M0.0 0H30V20H0.0Z" fill="#002b7f"/><path d="M10.0 0H30V20H10.0Z" fill="#fcd116"/><path d="M20.0 0H30V20H20.0Z" fill="#ce1126"/>',
  },
  BG: {
    name: "da Bulgária",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#fff"/><path d="M0 6.67H30V20H0Z" fill="#00966e"/><path d="M0 13.33H30V20H0Z" fill="#d62612"/>',
  },
  SI: {
    name: "da Eslovênia",
    svg: '<path d="M0 0.0H30V20H0Z" fill="#fff"/><path d="M0 6.67H30V20H0Z" fill="#005da4"/><path d="M0 13.33H30V20H0Z" fill="#ed1c24"/><path d="M6 3.5H11V8.5A2.5 2.5 0 0 1 6 8.5Z" fill="#005da4"/><path d="M6.5 8.5 8.5 5.5 10.5 8.5Z" fill="#fff"/>',
  },
  TW: {
    name: "de Taiwan",
    svg: '<path d="M0 0H30V20H0Z" fill="#fe0000"/><path d="M0 0H15V10H0Z" fill="#000095"/><circle cx="7.5" cy="5" r="2.6" fill="#fff"/><path d="M7.5 .8 8.4 3H6.6ZM7.5 9.2 6.6 7H8.4ZM3.300 5 5.5 4.100V5.900ZM11.7 5 9.5 5.900V4.100Z" fill="#fff"/>',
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
