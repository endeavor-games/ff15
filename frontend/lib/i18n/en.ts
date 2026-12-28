import type { Dict } from "./pt.ts";

const regions = new Intl.DisplayNames("en", { type: "region" });

// O país pode chegar como nome solto, que não é código e faz o Intl lançar RangeError.
function country(code: string): string {
  let name = code;
  try {
    name = regions.of(code) ?? code;
  } catch {}
  return code === "US" || code === "NL" ? `the ${name}` : name;
}

export const en: Dict = {
  locale: "en-US",
  site: {
    title: "FF15",
    description: "Build a team of professional League of Legends players and play Worlds.",
    notFoundTitle: "Page not found",
    notFoundText: "This address does not exist on the site.",
  },
  nav: {
    main: "Main",
    menu: "Menu",
    manager: "Manager",
    quick: "Quick match",
    leagues: "Leagues",
  },
  footer: {
    label: "Footer",
    howToPlay: "How to play",
    about: "About",
    faq: "FAQ",
    terms: "Terms",
    privacy: "Privacy",
    credits: "Credits",
    admin: "Admin",
    otherLanguage: "Português",
    dataFrom: "Data from",
    andFrom: "and",
    madeBy: "Made by",
    legal:
      "FF15 isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.",
  },
  home: {
    title: "Build your team and play Worlds",
    intro: "Pick five pro players, one per role, and face seven real teams.",
    start: "Start draft",
    quickText: "pick two teams and see who wins.",
    leaguesText: "simulate a whole season.",
  },
  common: {
    cancel: "Cancel",
    retry: "Try again",
    close: "Close",
    reduceEffects: "Reduce effects",
    enableEffects: "Turn on effects",
    loading: "Loading",
  },
  roles: {
    TOP: "Top",
    JUNGLE: "Jungle",
    MID: "Mid",
    ADC: "Bot",
    SUPPORT: "Support",
  },
  tiers: {
    BLIND: "Blind",
    IRON: "Iron",
    BRONZE: "Bronze",
    SILVER: "Silver",
    GOLD: "Gold",
    PLATINUM: "Platinum",
    EMERALD: "Emerald",
    MASTER: "Master",
    GRANDMASTER: "Grandmaster",
    CHALLENGER: "Challenger",
  },
  card: {
    hiddenRating: "hidden rating",
    rating: (rating, tier) => `rating ${rating}, ${tier}`,
  },
  draft: {
    yourTeam: "Your team",
    complete: "Team complete",
    teamRating: "Team rating",
    chemistry: "Chemistry",
    outOf100: "out of 100",
    fromCountry: (n, code) => `${n} players from ${country(code)}`,
    fromTeam: (n, team) => `${n} players from ${team}`,
    nothingShared: "No players share a country or a team",
    startWorlds: "Start Worlds",
    starting: "Starting…",
    draftAgain: "Draft again",
    seeDrafts: "See your drafts",
    round: (round) => `Round ${round} of 5`,
    roundHint: "Keep one card. The player takes their role and stays.",
    reroll: "Reroll cards",
    rerolling: "Rerolling…",
    rerolls: (left) =>
      left <= 0 ? "You have used all 3 rerolls" : `${left === 1 ? "1 reroll" : `${left} rerolls`} left for this draft`,
    leave: "Leave draft",
    yourPlayers: "Your players",
    roundCards: "Cards this round",
  },
  runStatus: {
    DRAFTING: "Draft in progress",
    ROSTER_LOCKED: "Team complete",
    TOURNAMENT_GROUPS: "Worlds, group stage",
    TOURNAMENT_PLAYOFFS: "Worlds, playoffs",
    COMPLETED: "Worlds finished",
    ABANDONED: "Closed",
  },
  lobby: {
    title: "New draft",
    intro: "Pick five players, one per role, and take the team to Worlds.",
    difficulty: "Difficulty",
    normal: "Normal",
    normalText: "You see the rating on every card.",
    challenger: "Challenger",
    challengerText: "Ratings only show once the team is complete.",
    drafts: "Your drafts",
    empty: "Drafts you start show up here.",
    openLabel: (when) => `Open draft from ${when}`,
    open: "Open",
    opening: "Opening…",
  },
  manager: {
    gone: "This draft no longer exists. Start a new one or open one from the list.",
    synced: "This had already changed in another tab. The screen is up to date now.",
    loadFailed: "Could not load your drafts. Check your connection.",
    startFailed: "Could not start the draft. Try again.",
    openFailed: "Could not open the draft. Try again.",
    pickFailed: "Could not pick the card. Try again.",
    rerollFailed: "Could not reroll the cards. Try again.",
    worldsFailed: "Could not start Worlds. Try again.",
    roundFailed: "Could not play the round. Try again.",
    replaceTitle: "Start another draft",
    replaceText: "This closes the draft in progress.",
    replaceConfirm: "Start another",
  },
};
