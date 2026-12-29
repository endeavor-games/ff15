/** Países com imagem em public/flags (flag-icons, MIT). */
export const FLAGS = "KR BR CN US FR CA ES PL DK SE CZ BE DE AU NL GR RO BG SI TW".split(" ");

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
