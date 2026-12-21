// Um Mundial pequeno, no formato que a API devolve.
export const seasons = [
  { id: 1, team_id: 1, team_name: "T1", team_acronym: "T1", season_id: 1, season_name: "LCK 2023 Spring" },
  { id: 9, team_id: 3, team_name: "Gen.G", team_acronym: "GEN", season_id: 2, season_name: "LCK 2024 Spring" },
];
const ids = [0, 1, 2, 3, 4, 5, 6, 7];
export const teams = ids.map((id) => ({
  id,
  name: id === 0 ? "Seu Time" : id === 1 ? "T1" : `S${id}`,
  is_user: id === 0,
  overall: id === 0 ? 82 : 101.7,
  chemistry: id === 0 ? 54 : 88,
  team_season_id: id || null,
}));
export const match = (id, phase, a, b, extra = {}) => ({
  id, phase, round_num: 1, team_a_id: a, team_b_id: b, match_format: phase === "FINALS" ? "BO5" : "BO3",
  played: false, winner_id: null, score_a: 0, score_b: 0, narrative_log: null, games_narrative: null, ...extra,
});
export const won = (id, phase, a, b, winner) =>
  match(id, phase, a, b, { played: true, winner_id: winner, score_a: winner === a ? 2 : 1, score_b: winner === b ? 2 : 1 });
export const state = (phase, matches = [], extra = {}) => ({
  phase, current_round: 1, teams, matches, standings: {}, champion_id: null, user_final_rank: null, ...extra,
});
