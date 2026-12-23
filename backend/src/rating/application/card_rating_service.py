"""CardRatingService — overall por player_season (a carta do Manager).

Roda a mesma fórmula que RatingService, mas por player_season em vez de por
titular de team_season, e memoiza o cohort por (role, season_id, region_id).
`get` é read-only: recomputar é sempre o CLI recompute_card_overalls.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from src.performance.application.ports import PlayerSeasonRepository
from src.rating.application.ports import CardDirectory, CardOverallCacheRepo
from src.rating.domain.calculator_v2 import (
    DEFAULT_RATING_V2_CONFIG,
    OverallCalculatorV2,
    RatingV2Config,
)
from src.rating.domain.services import METRICS, OverallCalculator
from src.shared_kernel.value_objects import Role

_CALCULATOR = OverallCalculator()


class PlayerSeasonNotFound(Exception):
    def __init__(self, player_season_id: int) -> None:
        self.player_season_id = player_season_id
        super().__init__(f"player_season {player_season_id} não existe")


class CardNotRated(Exception):
    def __init__(self, player_season_id: int) -> None:
        self.player_season_id = player_season_id
        super().__init__(
            f"player_season {player_season_id} sem overall — "
            f"rode python -m scripts.recompute_card_overalls"
        )


@dataclass(frozen=True)
class RatedCard:
    player_season_id: int
    overall: float
    cohort_size: int
    role: Role
    computed_at: datetime


@dataclass
class CardRecomputeReport:
    recomputed: int = 0
    skipped: list[tuple[int, str]] = field(default_factory=list)
    cohorts_queried: int = 0


class CardRatingService:
    def __init__(
        self,
        player_seasons: PlayerSeasonRepository,
        directory: CardDirectory,
        cache: CardOverallCacheRepo,
        rating_config: RatingV2Config | None = None,
    ) -> None:
        self._player_seasons = player_seasons
        self._directory = directory
        self._cache = cache
        self._calculator_v2 = OverallCalculatorV2(config=rating_config or DEFAULT_RATING_V2_CONFIG)

    def recompute(
        self, season_id: int | None = None, version: int = 1
    ) -> CardRecomputeReport:
        report = CardRecomputeReport()
        refs = self._directory.card_refs(season_id)
        refs_by_id = {ps_id: ref for ps_id, ref in refs}

        groups: dict[tuple[Role, int, int], list[int]] = {}
        for ps_id, ref in refs:
            groups.setdefault(
                (ref.role, ref.season_id, ref.region_id), []
            ).append(ps_id)

        now = _now()
        watermarks: dict[int, datetime | None] = {}
        for (role, s_id, region_id), ps_ids in groups.items():
            cohort = self._player_seasons.list_for_cohort(role, s_id, region_id)
            report.cohorts_queried += 1
            if not cohort:
                for ps_id in ps_ids:
                    report.skipped.append((ps_id, "cohort vazio"))
                continue
            by_id = {c.id: c for c in cohort}
            cohort_metrics = {
                m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS
            }
            if s_id not in watermarks:
                watermarks[s_id] = self._directory.source_watermark(s_id)
            watermark = watermarks[s_id]

            accolades_map: dict[int, list] = {}
            if version == 2 and hasattr(self._directory, "accolades_for_cards"):
                accolades_map = self._directory.accolades_for_cards(ps_ids)

            for ps_id in ps_ids:
                ps = by_id.get(ps_id)
                if ps is None:
                    report.skipped.append(
                        (ps_id, "não está no próprio cohort")
                    )
                    continue

                if version == 2:
                    ref = refs_by_id.get(ps_id)
                    region_code = ref.region_code if ref else "DEFAULT"
                    accs = accolades_map.get(ps_id, [])
                    overall = self._calculator_v2.compute(
                        role,
                        ps.as_metrics_dict(),
                        cohort_metrics,
                        region_code=region_code,
                        accolades=accs,
                        games_played=ps.games_played,
                    ).overall
                else:
                    overall = _CALCULATOR.compute(
                        role, ps.as_metrics_dict(), cohort_metrics
                    ).value

                self._cache.upsert(
                    ps_id, overall, len(cohort), watermark, now
                )
                report.recomputed += 1
        return report

    def get(self, player_season_id: int) -> RatedCard:
        ref = self._directory.resolve(player_season_id)
        if ref is None:
            raise PlayerSeasonNotFound(player_season_id)
        row = self._cache.get(player_season_id)
        if row is None:
            raise CardNotRated(player_season_id)
        return RatedCard(
            player_season_id=player_season_id,
            overall=float(row.overall),
            cohort_size=row.cohort_size,
            role=ref.role,
            computed_at=row.computed_at,
        )


def _now() -> datetime:
    return datetime.now(UTC)
