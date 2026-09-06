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
};

export function getCountryFlag(country: string | null | undefined): string {
  if (!country) return "🌐";
  const trimmed = country.trim();
  return COUNTRY_FLAGS[trimmed] || "🌐";
}
