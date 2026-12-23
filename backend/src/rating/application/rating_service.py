"""RatingService — orquestra cohort + OverallCalculator + cache read-through."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from src.performance.application.ports import PlayerSeasonRepository
from src.rating.application.ports import (
    CardOverallCacheRepo,
    OverallCacheRepo,
    TeamSeasonDirectory,
)
from src.rating.domain.calculator_v2 import (
    DEFAULT_RATING_V2_CONFIG,
    OverallCalculatorV2,
    RatingV2Config,
)
from src.rating.domain.entities import TeamSeasonOverall
from src.rating.domain.services import (
    METRICS,
    IncompleteRoster,
    OverallCalculator,
    select_starters,
)
from src.rating.domain.value_objects import Overall, TeamOverall
from src.shared_kernel.value_objects import Role

_CALCULATOR = OverallCalculator()


class TeamSeasonNotFound(Exception):
    def __init__(self, team_season_id: int) -> None:
        self.team_season_id = team_season_id
        super().__init__(f"team_season {team_season_id} não existe")


class SeasonHasNoData(Exception):
    def __init__(self, season_id: int) -> None:
        self.season_id = season_id
        super().__init__(f"season {season_id} não tem player_seasons")


class EmptyCohort(Exception):
    """Nenhum player_season no cohort (role + season + região) do titular.

    Guard defensivo: pós-TD-1 isso é inalcançável com o schema atual — o titular
    é sempre membro do próprio cohort (`list_for_cohort` filtra pelos mesmos três
    predicados que ele satisfaz por construção). Mantido para proteger contra
    regressão futura na definição de cohort; se disparar, o shrinkage cairia 100%
    na ROLE_BASELINE e o overall não teria base local nenhuma."""

    def __init__(self, role: Role, team_season_id: int) -> None:
        self.role = role
        self.team_season_id = team_season_id
        super().__init__(
            f"cohort vazio para role {role.value} "
            f"(team_season {team_season_id}) — não deveria ocorrer para um "
            f"titular válido (guard defensivo)"
        )


@dataclass(frozen=True)
class RatedTeam:
    overall: TeamOverall
    from_cache: bool


@dataclass(frozen=True)
class SkippedTeamSeason:
    team_season_id: int
    reason: str


@dataclass
class RecomputeReport:
    recomputed: int = 0
    skipped: list[SkippedTeamSeason] = field(default_factory=list)


class RatingService:
    def __init__(
        self,
        player_seasons: PlayerSeasonRepository,
        directory: TeamSeasonDirectory,
        cache: OverallCacheRepo,
        card_cache: CardOverallCacheRepo | None = None,
        version: int = 2,
        rating_config: RatingV2Config | None = None,
    ) -> None:
        self._player_seasons = player_seasons
        self._directory = directory
        self._cache = cache
        self._card_cache = card_cache
        self.version = version
        self._calculator_v2 = OverallCalculatorV2(config=rating_config or DEFAULT_RATING_V2_CONFIG)

    def compute(self, team_season_id: int) -> TeamOverall:
        ref = self._directory.resolve(team_season_id)
        if ref is None:
            raise TeamSeasonNotFound(team_season_id)
        starters = select_starters(
            self._player_seasons.list_for_team_season(team_season_id)
        )
        role_overalls: dict[Role, Overall] = {}
        for role, starter in starters.items():
            if self._card_cache is not None:
                cached_card = self._card_cache.get(starter.id)
                if cached_card is not None:
                    role_overalls[role] = Overall(float(cached_card.overall))
                    continue

            cohort = self._player_seasons.list_for_cohort(
                role, ref.season_id, ref.region_id
            )
            if not cohort:
                raise EmptyCohort(role, team_season_id)
            cohort_metrics = {
                m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS
            }
            if self.version == 2:
                region_code = getattr(ref, "region_code", "DEFAULT")
                v2_res = self._calculator_v2.compute(
                    role,
                    starter.as_metrics_dict(),
                    cohort_metrics,
                    region_code=region_code,
                    games_played=starter.games_played,
                )
                role_overalls[role] = Overall(v2_res.overall)
            else:
                role_overalls[role] = _CALCULATOR.compute(
                    role, starter.as_metrics_dict(), cohort_metrics
                )
        return TeamOverall.from_role_overalls(team_season_id, role_overalls)

    def get(self, team_season_id: int) -> RatedTeam:
        ref = self._directory.resolve(team_season_id)
        if ref is None:
            raise TeamSeasonNotFound(team_season_id)
        watermark = self._directory.source_watermark(ref.season_id)
        if watermark is None:
            raise SeasonHasNoData(ref.season_id)
        cached = self._cache.get(team_season_id)
        # Buracos conhecidos do watermark (MAX(player_seasons.created_at) da
        # season) — aceitáveis pro modelo atual, mas não redescubra:
        #   (a) edição in-place de player_seasons não é pega (não há updated_at);
        #   (b) DELETE de player_seasons baixa o MAX vivo, então cached >=
        #       watermark continua e serve número de linhas que não existem mais;
        #   (c) created_at usa now() do Postgres = início da transação, então um
        #       ingest longo pode gravar linhas com timestamp anterior a um
        #       watermark já cacheado.
        if cached is not None and cached.source_watermark >= watermark:
            return RatedTeam(_from_cache(cached), from_cache=True)
        result = self.compute(team_season_id)
        self._cache.upsert(
            team_season_id,
            result.geral.value,
            {role.value: o.value for role, o in result.role_overalls.items()},
            watermark,
            _now(),
        )
        return RatedTeam(result, from_cache=False)

    def recompute(self, season_id: int | None) -> RecomputeReport:
        report = RecomputeReport()
        for team_season_id in self._directory.team_season_ids(season_id):
            ref = self._directory.resolve(team_season_id)
            if ref is None:
                continue
            watermark = self._directory.source_watermark(ref.season_id)
            if watermark is None:
                report.skipped.append(
                    SkippedTeamSeason(team_season_id, "season sem player_seasons")
                )
                continue
            try:
                result = self.compute(team_season_id)
            except IncompleteRoster as e:
                report.skipped.append(
                    SkippedTeamSeason(
                        team_season_id,
                        f"roster incompleto: {[r.value for r in e.missing_roles]}",
                    )
                )
                continue
            except EmptyCohort as e:
                report.skipped.append(
                    SkippedTeamSeason(
                        team_season_id, f"cohort vazio para role {e.role.value}"
                    )
                )
                continue
            self._cache.upsert(
                team_season_id,
                result.geral.value,
                {role.value: o.value for role, o in result.role_overalls.items()},
                watermark,
                _now(),
            )
            report.recomputed += 1
        return report


def _now() -> datetime:
    return datetime.now(UTC)


def _from_cache(row: TeamSeasonOverall) -> TeamOverall:
    role_overalls = {Role(k): Overall(v) for k, v in row.role_overalls.items()}
    return TeamOverall(row.team_season_id, role_overalls, Overall(float(row.geral)))
