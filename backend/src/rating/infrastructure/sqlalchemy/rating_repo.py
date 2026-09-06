from __future__ import annotations

from sqlalchemy.orm import Session

from src.rating.domain.calculator_v2 import DEFAULT_RATING_V2_CONFIG, RatingV2Config
from src.rating.domain.entities import RatingV2ConfigModel


class SqlAlchemyRatingConfigRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_config(self) -> RatingV2Config:
        try:
            row = self._session.get(RatingV2ConfigModel, 1)
            if row is not None:
                return RatingV2Config(
                    anchor_ovr=float(row.anchor_ovr),
                    spread_scale=float(row.spread_scale),
                    lck_multiplier=float(row.lck_multiplier),
                    lpl_multiplier=float(row.lpl_multiplier),
                    lec_multiplier=float(row.lec_multiplier),
                    lcs_multiplier=float(row.lcs_multiplier),
                    cblol_multiplier=float(row.cblol_multiplier),
                    max_accolade_bonus=float(row.max_accolade_bonus),
                )
        except Exception:
            pass
        return DEFAULT_RATING_V2_CONFIG

    def save_config(self, config: RatingV2Config) -> None:
        row = self._session.get(RatingV2ConfigModel, 1)
        if row is None:
            row = RatingV2ConfigModel(id=1)
            self._session.add(row)

        row.anchor_ovr = config.anchor_ovr
        row.spread_scale = config.spread_scale
        row.lck_multiplier = config.lck_multiplier
        row.lpl_multiplier = config.lpl_multiplier
        row.lec_multiplier = config.lec_multiplier
        row.lcs_multiplier = config.lcs_multiplier
        row.cblol_multiplier = config.cblol_multiplier
        row.max_accolade_bonus = config.max_accolade_bonus
        self._session.flush()
