"""fix rating_v2_configs seeded league defaults (LEC/LCS/CBLOL)

0014 seeded lec/lcs/cblol_multiplier = 1.00, contradicting the actual
LEAGUE_FACTORS calibration (0.76 / 0.65 / 0.56) that OverallCalculatorV2
always used. Correct the seed row, but only where it still holds the
original wrong defaults — an operator's own edit via the admin panel is
left untouched.

Revision ID: 0015
Revises: 0014
Create Date: 2026-09-10
"""
from decimal import Decimal
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0015"
down_revision: Union[str, Sequence[str], None] = "0014"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OLD = {"lec": "1.00", "lcs": "1.00", "cblol": "1.00"}
_NEW = {"lec": "0.76", "lcs": "0.65", "cblol": "0.56"}


def _params(**values: str) -> dict[str, Decimal]:
    # Bind as Decimal so the driver sends numeric params: psycopg 3 binds
    # server-side and Postgres rejects `numeric = varchar`.
    return {name: Decimal(value) for name, value in values.items()}


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE rating_v2_configs
            SET lec_multiplier = :new_lec,
                lcs_multiplier = :new_lcs,
                cblol_multiplier = :new_cblol
            WHERE id = 1
              AND lec_multiplier = :old_lec
              AND lcs_multiplier = :old_lcs
              AND cblol_multiplier = :old_cblol
            """
        ).bindparams(
            **_params(
                new_lec=_NEW["lec"], new_lcs=_NEW["lcs"], new_cblol=_NEW["cblol"],
                old_lec=_OLD["lec"], old_lcs=_OLD["lcs"], old_cblol=_OLD["cblol"],
            )
        )
    )
    op.alter_column("rating_v2_configs", "lec_multiplier", server_default=_NEW["lec"])
    op.alter_column("rating_v2_configs", "lcs_multiplier", server_default=_NEW["lcs"])
    op.alter_column("rating_v2_configs", "cblol_multiplier", server_default=_NEW["cblol"])


def downgrade() -> None:
    op.alter_column("rating_v2_configs", "lec_multiplier", server_default=_OLD["lec"])
    op.alter_column("rating_v2_configs", "lcs_multiplier", server_default=_OLD["lcs"])
    op.alter_column("rating_v2_configs", "cblol_multiplier", server_default=_OLD["cblol"])
    op.execute(
        sa.text(
            """
            UPDATE rating_v2_configs
            SET lec_multiplier = :old_lec,
                lcs_multiplier = :old_lcs,
                cblol_multiplier = :old_cblol
            WHERE id = 1
              AND lec_multiplier = :new_lec
              AND lcs_multiplier = :new_lcs
              AND cblol_multiplier = :new_cblol
            """
        ).bindparams(
            **_params(
                old_lec=_OLD["lec"], old_lcs=_OLD["lcs"], old_cblol=_OLD["cblol"],
                new_lec=_NEW["lec"], new_lcs=_NEW["lcs"], new_cblol=_NEW["cblol"],
            )
        )
    )
