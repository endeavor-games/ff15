import {
  Card,
  LeagueBracketResponse,
  LeagueResult,
  LeagueStandingsResponse,
  RoundPlayResult,
  Run,
  RunSummary,
  Season,
  SimulateMatchRequest,
  SimulatedMatch,
  TeamSeason,
  Tournament,
} from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: unknown,
    message?: string
  ) {
    super(message || (typeof detail === "string" ? detail : `HTTP ${status}`));
    this.name = "ApiError";
  }
}

const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
).replace(/\/$/, "");

let playerId: string | undefined;

/** Id anônimo deste navegador: é ele que diz ao servidor quais partidas são suas. */
function getPlayerId(): string {
  if (playerId) return playerId;
  try {
    playerId = localStorage.getItem("ff15_player_id") ?? crypto.randomUUID();
    localStorage.setItem("ff15_player_id", playerId);
  } catch {
    // Armazenamento bloqueado: o id vale só até recarregar a página.
    playerId ??= crypto.randomUUID();
  }
  return playerId;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(path.startsWith("/runs") && { "X-Player-Id": getPlayerId() }),
      ...options?.headers,
    },
  });

  if (!res.ok) {
    let detail: unknown = `HTTP ${res.status}: ${res.statusText}`;
    try {
      const data = await res.json();
      if (data && data.detail !== undefined) {
        detail = data.detail;
      }
    } catch {
      // JSON parse fallback
    }
    const message =
      typeof detail === "string" ? detail : JSON.stringify(detail);
    throw new ApiError(res.status, detail, message);
  }

  return res.json() as Promise<T>;
}

export const api = {
  async getHealth(): Promise<{ status: string }> {
    return request<{ status: string }>("/health");
  },

  async startRun(
    params?:
      | { seed?: number | null; difficulty?: "normal" | "challenger" }
      | number
      | null
  ): Promise<Run> {
    let body: Record<string, unknown> = {};
    if (typeof params === "number") {
      body = { seed: params };
    } else if (params && typeof params === "object") {
      if (params.seed !== undefined && params.seed !== null) {
        body.seed = params.seed;
      }
      if (params.difficulty) {
        body.difficulty = params.difficulty;
      }
    }
    return request<Run>("/runs", {
      method: "POST",
      body: JSON.stringify(body),
    });
  },

  async listRuns(): Promise<RunSummary[]> {
    return request<RunSummary[]>("/runs");
  },

  async getRun(runId: number): Promise<Run> {
    return request<Run>(`/runs/${runId}`);
  },

  async pickCard(runId: number, playerSeasonId: number): Promise<Run> {
    return request<Run>(`/runs/${runId}/pick`, {
      method: "POST",
      body: JSON.stringify({ player_season_id: playerSeasonId }),
    });
  },

  async rerollHand(runId: number): Promise<Run> {
    return request<Run>(`/runs/${runId}/reroll`, {
      method: "POST",
    });
  },

  async listSeasons(): Promise<Season[]> {
    return request<Season[]>("/roster/seasons");
  },

  async listTeamSeasons(): Promise<TeamSeason[]> {
    return request<TeamSeason[]>("/roster/team-seasons");
  },

  async simulateMatch(req: SimulateMatchRequest): Promise<SimulatedMatch> {
    return request<SimulatedMatch>("/simulation/matches", {
      method: "POST",
      body: JSON.stringify(req),
    });
  },

  async getLeagueStandings(seasonId: number): Promise<LeagueStandingsResponse> {
    return request<LeagueStandingsResponse>(`/leagues/${seasonId}/standings`);
  },

  async getLeagueBracket(seasonId: number): Promise<LeagueBracketResponse> {
    return request<LeagueBracketResponse>(`/leagues/${seasonId}/bracket`);
  },

  async simulateLeague(
    seasonId: number,
    seed?: number | null,
    adminToken?: string | null
  ): Promise<LeagueResult> {
    // Refazer uma liga já simulada é só para admin.
    const query = adminToken ? "?force=true" : "";
    return request<LeagueResult>(`/leagues/${seasonId}/simulate${query}`, {
      method: "POST",
      headers: adminToken ? adminHeaders(adminToken) : undefined,
      body: JSON.stringify(seed !== undefined && seed !== null ? { seed } : {}),
    });
  },

  async startTournament(runId: number): Promise<Tournament> {
    return request<Tournament>(`/runs/${runId}/tournament/start`, {
      method: "POST",
    });
  },

  async getTournament(runId: number): Promise<Tournament> {
    return request<Tournament>(`/runs/${runId}/tournament`);
  },

  async playTournamentRound(runId: number): Promise<RoundPlayResult> {
    return request<RoundPlayResult>(`/runs/${runId}/tournament/play-round`, {
      method: "POST",
    });
  },
};

export interface RarityConfig {
  weight_horrivel: number;
  weight_ruim: number;
  weight_mediano: number;
  weight_bom: number;
  weight_muito_bom: number;
  weight_lendario: number;
}

export interface RatingV2ConfigData {
  anchor_ovr: number;
  spread_scale: number;
  lck_multiplier: number;
  lpl_multiplier: number;
  lec_multiplier: number;
  lcs_multiplier: number;
  cblol_multiplier: number;
  max_accolade_bonus: number;
}

export interface RecomputeResponse {
  status: string;
  entity: string;
  recomputed: number;
  duration_ms: number;
}

function adminHeaders(token: string) {
  return { "X-Admin-Token": token };
}

export const adminApi = {
  async getRarities(token: string): Promise<{ normal: RarityConfig; challenger: RarityConfig }> {
    return request<{ normal: RarityConfig; challenger: RarityConfig }>("/admin/config/rarity", {
      headers: adminHeaders(token),
    });
  },

  async updateRarity(difficulty: string, config: RarityConfig, token: string): Promise<RarityConfig> {
    return request<RarityConfig>(`/admin/config/rarity/${difficulty}`, {
      method: "PUT",
      headers: adminHeaders(token),
      body: JSON.stringify(config),
    });
  },

  async getRatingConfig(token: string): Promise<RatingV2ConfigData> {
    return request<RatingV2ConfigData>("/admin/config/rating", {
      headers: adminHeaders(token),
    });
  },

  async updateRatingConfig(config: RatingV2ConfigData, token: string): Promise<RatingV2ConfigData> {
    return request<RatingV2ConfigData>("/admin/config/rating", {
      method: "PUT",
      headers: adminHeaders(token),
      body: JSON.stringify(config),
    });
  },

  async resetConfig(token: string): Promise<{ status: string; message: string }> {
    return request<{ status: string; message: string }>("/admin/config/reset", {
      method: "POST",
      headers: adminHeaders(token),
    });
  },

  async recomputeCards(token: string): Promise<RecomputeResponse> {
    return request<RecomputeResponse>("/admin/recompute/cards", {
      method: "POST",
      headers: adminHeaders(token),
    });
  },

  async recomputeRatings(token: string): Promise<RecomputeResponse> {
    return request<RecomputeResponse>("/admin/recompute/ratings", {
      method: "POST",
      headers: adminHeaders(token),
    });
  },
};


