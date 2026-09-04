import {
  Card,
  LeagueResult,
  Run,
  RunSummary,
  Season,
  SimulateMatchRequest,
  SimulatedMatch,
  Standing,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    let errorDetail = `HTTP ${res.status}: ${res.statusText}`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") {
        errorDetail = data.detail;
      } else if (data.detail && typeof data.detail === "object") {
        errorDetail = JSON.stringify(data.detail);
      }
    } catch {
      // JSON parse fallback
    }
    throw new Error(errorDetail);
  }

  return res.json() as Promise<T>;
}

export const api = {
  async getHealth(): Promise<{ status: string }> {
    return request<{ status: string }>("/health");
  },

  async startRun(seed?: number | null): Promise<Run> {
    return request<Run>("/runs", {
      method: "POST",
      body: JSON.stringify(seed !== undefined && seed !== null ? { seed } : {}),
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

  async simulateMatch(req: SimulateMatchRequest): Promise<SimulatedMatch> {
    return request<SimulatedMatch>("/simulation/matches", {
      method: "POST",
      body: JSON.stringify(req),
    });
  },

  async getLeagueStandings(seasonId: number): Promise<Record<string, Standing[]>> {
    return request<Record<string, Standing[]>>(`/leagues/${seasonId}/standings`);
  },

  async getLeagueBracket(seasonId: number): Promise<unknown> {
    return request<unknown>(`/leagues/${seasonId}/bracket`);
  },

  async simulateLeague(
    seasonId: number,
    seed?: number | null,
    force: boolean = false
  ): Promise<LeagueResult> {
    const query = force ? "?force=true" : "";
    return request<LeagueResult>(`/leagues/${seasonId}/simulate${query}`, {
      method: "POST",
      body: JSON.stringify(seed !== undefined && seed !== null ? { seed } : {}),
    });
  },
};
