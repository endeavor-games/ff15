export type Role = "TOP" | "JUNGLE" | "MID" | "ADC" | "SUPPORT";

export interface Card {
  player_season_id: number;
  handle: string;
  role: Role;
  overall: number;
  cohort_size: number;
  team_name: string;
  season_year: number;
  season_split: string;
  region_code: string;
}

export interface Slot {
  role: Role;
  picked: Card | null;
}

export type RunStatus = "DRAFTING" | "ROSTER_LOCKED" | "ABANDONED";

export interface Run {
  id: number;
  seed: number;
  status: RunStatus;
  round: number;
  rerolls_remaining: number;
  slots: Slot[];
  hand: Card[] | null;
}

export interface RunSummary {
  id: number;
  seed: number;
  status: string;
  created_at: string;
}

export interface GameOut {
  game_number: number;
  blue_side_team_season_id: number;
  winner_team_season_id: number;
}

export type MatchFormat = "BO1" | "BO3" | "BO5";

export interface SimulateMatchRequest {
  team_season_a_id: number;
  team_season_b_id: number;
  match_format?: MatchFormat;
  seed?: number | null;
}

export interface SimulatedMatch {
  match_id: number;
  seed: number;
  winner_team_season_id: number;
  wins_a: number;
  wins_b: number;
  chemistry_modifier_a: number;
  chemistry_modifier_b: number;
  games: GameOut[];
  narrative_log: string[];
}

export interface Season {
  id: number;
  year: number;
  split_name: string;
  league: string;
  region: string;
}

export interface TeamSeason {
  id: number;
  team_id: number;
  team_name: string;
  team_acronym: string;
  season_id: number;
  season_name: string;
}


export interface Standing {
  team_season_id: number;
  wins: number;
  losses: number;
  games_won: number;
  games_lost: number;
  rank: number;
}

export interface FinalStanding {
  team_season_id: number;
  standing: number;
}

export interface PlayoffTie {
  slot: string;
  round: number;
  team_a_id: number;
  team_b_id: number;
  winner_id: number;
  match_id?: number | null;
  games_a?: number | null;
  games_b?: number | null;
}

export interface LeagueStandingsResponse {
  groups: Record<string, Standing[]>;
  final_standings: FinalStanding[];
}

export interface LeagueBracketResponse {
  ties: PlayoffTie[];
  champion_team_season_id: number;
}

export interface LeagueResult {
  season_id: number;
  seed: number;
  champion_team_season_id: number;
  groups: Record<string, Standing[]>;
  playoff: PlayoffTie[];
  final_standings: FinalStanding[];
}
