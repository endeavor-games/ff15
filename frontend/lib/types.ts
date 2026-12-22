export type Role = "TOP" | "JUNGLE" | "MID" | "ADC" | "SUPPORT";

export type RunDifficulty = "normal" | "challenger";

export interface GameActNarrative {
  phase: "early" | "mid" | "late";
  title: string;
  description: string;
}

export interface TimelineKill {
  /** Lado de quem abate. */
  side: "a" | "b";
  killer: Role;
  victim: Role;
  assists: Role[];
}

export interface TimelineEvent {
  minute: number;
  /** Torre com `place` "base" é uma das duas do Nexus; inibidor tem a rota em `place`. */
  kind: "fight" | "dragon" | "baron" | "tower" | "nexus" | "inhibitor" | "herald" | "elder";
  /** Quem ganhou o lance. */
  side: "a" | "b";
  place: "top" | "mid" | "bot" | "river" | "base";
  kills: TimelineKill[];
  stolen: boolean;
  /** Vantagem de ouro do lado A depois do lance. */
  gold: number;
}

export interface LineupPlayer {
  role: Role;
  handle: string;
  team: string;
  year: number;
}

export type Lineups = { a: LineupPlayer[]; b: LineupPlayer[] };

export interface GameNarrative {
  game_number: number;
  winner_name: string;
  loser_name: string;
  duration_min: number;
  kills_winner: number;
  kills_loser: number;
  mvp_handle?: string | null;
  acts: GameActNarrative[];
  /** Vazio nas partidas que ninguém assiste e ausente nas antigas. */
  timeline?: TimelineEvent[];
}

export interface Card {
  player_season_id: number;
  handle: string;
  role: Role;
  overall?: number | null;
  cohort_size: number;
  team_name: string;
  season_year: number;
  season_split: string;
  region_code: string;
  country?: string | null;
  league: string;
}

export interface Slot {
  role: Role;
  picked: Card | null;
}

export type RunStatus =
  | "DRAFTING"
  | "ROSTER_LOCKED"
  | "TOURNAMENT_GROUPS"
  | "TOURNAMENT_PLAYOFFS"
  | "COMPLETED"
  | "ABANDONED";

export interface Run {
  id: number;
  seed: number;
  status: RunStatus;
  difficulty?: RunDifficulty;
  round: number;
  rerolls_remaining: number;
  slots: Slot[];
  hand: Card[] | null;
  /** Nota do time e entrosamento (0 a 100); null enquanto falta carta. */
  team: { overall: number; chemistry: number } | null;
}

export interface RunSummary {
  id: number;
  seed: number;
  status: string;
  difficulty?: RunDifficulty;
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
  games_narrative: GameNarrative[];
  rosters?: Lineups;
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

export type TournamentPhase =
  | "GROUPS"
  | "QUARTERS"
  | "SEMIS"
  | "FINALS"
  | "COMPLETED";

export interface TournamentTeam {
  id: number;
  name: string;
  is_user: boolean;
  overall: number;
  chemistry: number;
  team_season_id?: number | null;
}

export interface TournamentMatch {
  id: string;
  phase: string;
  round_num: number;
  group_name?: string | null;
  team_a_id: number;
  team_b_id: number;
  match_format: MatchFormat;
  played: boolean;
  winner_id?: number | null;
  score_a: number;
  score_b: number;
  narrative_log?: string[] | null;
  games_narrative?: GameNarrative[] | null;
  /** Só nas partidas do seu time. */
  rosters?: Lineups | null;
}

export type GroupMatch = TournamentMatch;
export type PlayoffSeries = TournamentMatch;

export interface GroupStandingRow {
  team_id: number;
  team_name: string;
  is_user: boolean;
  wins: number;
  losses: number;
  game_diff: number;
  rank: number;
}

export interface TournamentStateData {
  phase: string;
  current_round: number;
  teams: TournamentTeam[];
  matches: TournamentMatch[];
  standings: Record<string, GroupStandingRow[]>;
  champion_id?: number | null;
  user_final_rank?: string | null;
}

export interface Tournament {
  id: number;
  run_id: number;
  current_phase: TournamentPhase;
  current_round: number;
  state_data: TournamentStateData;
  created_at: string;
  updated_at: string;
}

export type TournamentState = Tournament;

export interface RoundPlayResult {
  tournament: Tournament;
  last_user_match: TournamentMatch | null;
}

